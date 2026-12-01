from django.db import transaction
from api.models import Area
from api.models.timetable import HorarioTimetable, PeriodoLetivo, CelulaTimetable
from api.enumerations.timetable_enumerations.dia_semana_enum import DiaSemana
from .configuracao_service import obter_configuracao_grade

class CelulasService:
    """
    Serviço responsável por ler os dados crus (desnormalizados) do EduPage,
    cruzar os IDs e convertê-los em instâncias reais de CelulaTimetable no banco.
    """

    def obter_semestre_atual(self):
        """Obtém o período explicitamente associado ao ID da grade configurada."""
        configuracao = obter_configuracao_grade()
        periodo, _ = PeriodoLetivo.objects.update_or_create(
            nome=configuracao.periodo_nome,
            defaults={
                'data_inicio': configuracao.data_inicio,
                'data_fim': configuracao.data_fim,
                'ativo': True,
            },
        )
        # Um nome novo no .env não pode deixar a grade anterior ativa no
        # mesmo intervalo: isso duplicaria a visualização e os bloqueios.
        periodos_antigos = PeriodoLetivo.objects.filter(
            data_inicio__lte=configuracao.data_fim,
            data_fim__gte=configuracao.data_inicio,
        ).exclude(pk=periodo.pk)
        ids_antigos = list(periodos_antigos.values_list('pk', flat=True))
        if ids_antigos:
            from .reservas_timetable_service import ReservasTimetableService
            ReservasTimetableService.limpar_reservas_timetable(ids_antigos)
            CelulaTimetable.objects.filter(periodo_letivo_id__in=ids_antigos).delete()
        return periodo

    def traduzir_dias(self, days):
        """
        Converte a bit do EduPage que representa o dia da semana (ex: '00100 = quarta-feira') para a constante TextChoices (Quarta-feira)
        """
        if not days or len(days) < 5:
            return None
            
        # O padrão do EduPage da esquerda pra direita: Seg, Ter, Qua, Qui, Sex
        mapa_dias = {
            0: DiaSemana.SEGUNDA.value,
            1: DiaSemana.TERCA.value,
            2: DiaSemana.QUARTA.value,
            3: DiaSemana.QUINTA.value,
            4: DiaSemana.SEXTA.value
        }
        
        for index, char in enumerate(days[:5]):
            if char == '1':
                return mapa_dias.get(index)
        return None

    def encontrar_tabela(self, tabelas, nome):

        # atalho para buscar os data_rows de uma tabela específica dentro do JSON bruto
        return next((t["data_rows"] for t in tabelas if t["id"] == nome), [])

    # Decorador de método de segurança para garantir a integridade dos dados.
    # O Django envelopa a função e só entrega seu retorno quando ela terminar.
    @transaction.atomic 
    def processar_e_salvar_aulas(self, tabelas):
        """
        Recebe o JSON completo do EduPage e desnormaliza as aulas (cards + lessons)
        criando instâncias físicas na tabela CelulaTimetable.
        Envolto em transaction.atomic para garantir que ou salva tudo, ou não salva nada em caso de erro.
        """
        semestre_ativo = self.obter_semestre_atual()
        
        # 1. Extração dos dicionários do JSON
        dados_cards = self.encontrar_tabela(tabelas, "cards")
        dados_lessons = self.encontrar_tabela(tabelas, "lessons")
        dados_subjects = self.encontrar_tabela(tabelas, "subjects")
        dados_teachers = self.encontrar_tabela(tabelas, "teachers")
        dados_classes = self.encontrar_tabela(tabelas, "classes")
        
        # Criação de índices (dicionários rápidos) para buscar por ID sem precisar rodar `for` toda hora
        idx_lessons = { l["id"]: l for l in dados_lessons }
        idx_subjects = { s["id"]: s.get("name", "") for s in dados_subjects }
        idx_teachers = { t["id"]: t.get("name", "") for t in dados_teachers }
        idx_classes = { c["id"]: c.get("name", "") for c in dados_classes }
        
        # Limpa as células antigas DESSA SINCROMIZAÇÃO para não duplicar aulas toda vez que rodarmos o script
        # Por isso utilizo o decorador assinado na função
        from .reservas_timetable_service import ReservasTimetableService
        ReservasTimetableService.limpar_reservas_timetable([semestre_ativo.id])
        CelulaTimetable.objects.filter(periodo_letivo=semestre_ativo).delete()
        
        celulas_para_salvar = []
        
        # 2. Iterar sobre todos os cartões (os bloquinhos reais do horário)
        for card in dados_cards:
            lesson_id = card.get("lessonid")
            lesson = idx_lessons.get(lesson_id)
            
            if not lesson:
                continue
                
            # Extração de IDs dos relacionamentos
            subject_id = lesson.get("subjectid")
            teacher_ids = lesson.get("teacherids", [])
            class_ids = lesson.get("classids", [])
            classroom_ids = card.get("classroomids", [])
            period_id = card.get("period")
            days = card.get("days")
            duracao = lesson.get("durationperiods", 1)
            
            if not classroom_ids or not period_id:
                continue
                
            sala_edupage_id = classroom_ids[0]
            
            # Resolução dos nomes em texto
            disciplina = idx_subjects.get(subject_id, "Desconhecida")
            
            # Pode ter mais de um professor ou turma na mesma aula, então juntamos com vírgula
            professor = ", ".join(filter(None, [idx_teachers.get(t_id) for t_id in teacher_ids]))
            turma = ", ".join(filter(None, [idx_classes.get(c_id) for c_id in class_ids]))
            
            dia_traduzido = self.traduzir_dias(days)
            if not dia_traduzido:
                continue
                
            # Buscar no banco as instâncias reais vinculadas
            area_banco = Area.objects.filter(edupage_id=sala_edupage_id).first()
            period_id_int = int(period_id)
            horario_banco = HorarioTimetable.objects.filter(edupage_id=period_id_int).first()
            
            # Se a sala ou horário não estiverem no nosso banco, ignoramos a criação dessa célula
            if not area_banco or not horario_banco:
                continue
                
            # Calculamos a hora real de início e fim baseando-se na duração de períodos letivos
            horario_banco_fim = HorarioTimetable.objects.filter(edupage_id=period_id_int + duracao - 1).first()
            hora_inicio = horario_banco.horario_inicio
            hora_fim = horario_banco_fim.horario_fim if horario_banco_fim else horario_banco.horario_fim
                
            celulas_para_salvar.append(
                CelulaTimetable(
                    area=area_banco,
                    periodo_letivo=semestre_ativo,
                    horario=horario_banco,
                    horario_inicio=hora_inicio,
                    horario_fim=hora_fim,
                    disciplina=disciplina[:150],  # [:150] garante que não ultrapassará o max_length do model
                    professor=professor[:150],
                    turma=turma[:100],
                    dia_semana=dia_traduzido,
                    duracao_periodos=duracao,
                    edupage_card_id=card.get("id")
                )
            )
            
        # 3. Salva tudo de uma vez de forma performática no banco de dados
        if celulas_para_salvar:
            CelulaTimetable.objects.bulk_create(celulas_para_salvar)
            
        return celulas_para_salvar
