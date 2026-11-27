from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Setor
from api.enumerations.auditoria_enumerations import AcaoAuditoria
from api.permissions.regras_comuns import SomenteAdmin
from api.serializers.setor_serializer import SetorSerializer
from api.services.auditoria import foto, registrar_auditoria
from .view_helpers import listar


class SetorListCreateView(APIView):
    permission_classes = [SomenteAdmin]

    def get(self, request):
        setores = Setor.objects.prefetch_related('administradores')
        return listar(request, setores, SetorSerializer)

    def post(self, request):
        serializer = SetorSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                setor = serializer.save()
                registrar_auditoria(request.user, AcaoAuditoria.CRIAR, setor, depois=foto(setor))
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SetorDetailView(APIView):
    permission_classes = [SomenteAdmin]

    def get(self, request, pk):
        setor = get_object_or_404(Setor, pk=pk)
        return Response(SetorSerializer(setor).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        return self._salvar(request, pk, parcial=False)

    def patch(self, request, pk):
        return self._salvar(request, pk, parcial=True)

    def _salvar(self, request, pk, parcial):
        setor = get_object_or_404(Setor, pk=pk)
        antes = foto(setor)
        serializer = SetorSerializer(setor, data=request.data, partial=parcial)
        if serializer.is_valid():
            with transaction.atomic():
                serializer.save()
                registrar_auditoria(request.user, AcaoAuditoria.EDITAR, setor, antes=antes, depois=foto(setor))
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        setor = get_object_or_404(Setor, pk=pk)
        em_uso = (
            setor.administradores.exists()
            or setor.tipos_recurso.exists()
            or setor.areas.exists()
            or setor.veiculos.exists()
        )
        if em_uso:
            return Response(
                {'detail': 'Este setor está em uso por administradores, tipos de recurso, áreas ou veículos. Troque o setor deles antes de excluir.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            registrar_auditoria(request.user, AcaoAuditoria.EXCLUIR, setor, antes=foto(setor))
            setor.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
