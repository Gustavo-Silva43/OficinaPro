from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db.models import Q

from .models import OrdemServico, Cliente, Veiculo, Mecanico, Peca
from .forms import (
    OrdemServicoForm, ItemPecaFormSet, ItemMaoObraFormSet,
    ClienteForm, VeiculoForm,
)
from .pdf_generator import gerar_pdf_os


# ── Ordens de Serviço ─────────────────────────────────────────────────────────

@login_required
def lista_ordens(request):
    q      = request.GET.get('q', '')
    status = request.GET.get('status', '')
    ordens = OrdemServico.objects.select_related('cliente', 'veiculo').all()

    if q:
        ordens = ordens.filter(
            Q(cliente__nome__icontains=q) |
            Q(veiculo__placa__icontains=q) |
            Q(descricao_servico__icontains=q)
        )
    if status:
        ordens = ordens.filter(status=status)

    return render(request, 'ordens/lista_ordens.html', {
        'ordens': ordens,
        'q': q,
        'status_filtro': status,
        'status_choices': OrdemServico.STATUS_CHOICES,
    })


@login_required
def detalhe_ordem(request, pk):
    ordem = get_object_or_404(
        OrdemServico.objects.select_related('cliente', 'veiculo')
                            .prefetch_related('itens_peca__peca', 'itens_mo__mecanico'),
        pk=pk,
    )
    return render(request, 'ordens/detalhe_ordem.html', {'ordem': ordem})


@login_required
def nova_ordem(request):
    if request.method == 'POST':
        form         = OrdemServicoForm(request.POST)
        formset_peca = ItemPecaFormSet(request.POST, prefix='pecas')
        formset_mo   = ItemMaoObraFormSet(request.POST, prefix='mo')

        form_valido  = form.is_valid()
        peca_valido  = formset_peca.is_valid()
        mo_valido    = formset_mo.is_valid()

        if form_valido and peca_valido and mo_valido:
            try:
                ordem = form.save()
                formset_peca.instance = ordem
                formset_mo.instance   = ordem
                formset_peca.save()
                formset_mo.save()
                messages.success(request, f'OS criada com sucesso!')
                return redirect('detalhe_ordem', pk=ordem.pk)
            except Exception as e:
                messages.error(request, f'Erro ao salvar: {str(e)}')
        else:
            # Mostra quais campos têm erro
            if not form_valido:
                for field, erros in form.errors.items():
                    messages.error(request, f'Campo "{field}": {erros.as_text()}')
            if not peca_valido:
                messages.error(request, 'Verifique os campos de Peças.')
            if not mo_valido:
                messages.error(request, 'Verifique os campos de Mão de Obra.')

    else:
        form         = OrdemServicoForm()
        formset_peca = ItemPecaFormSet(prefix='pecas')
        formset_mo   = ItemMaoObraFormSet(prefix='mo')
        form.fields['veiculo'].queryset = Veiculo.objects.none()

    return render(request, 'ordens/form_ordem.html', {
        'form': form,
        'formset_peca': formset_peca,
        'formset_mo': formset_mo,
        'titulo': 'Nova Ordem de Serviço',
    })


@login_required
def editar_ordem(request, pk):
    ordem = get_object_or_404(OrdemServico, pk=pk)
    if request.method == 'POST':
        form         = OrdemServicoForm(request.POST, instance=ordem)
        formset_peca = ItemPecaFormSet(request.POST, instance=ordem, prefix='pecas')
        formset_mo   = ItemMaoObraFormSet(request.POST, instance=ordem, prefix='mo')

        form_valido = form.is_valid()
        peca_valido = formset_peca.is_valid()
        mo_valido   = formset_mo.is_valid()

        if form_valido and peca_valido and mo_valido:
            try:
                form.save()
                formset_peca.save()
                formset_mo.save()
                messages.success(request, 'OS atualizada com sucesso!')
                return redirect('detalhe_ordem', pk=ordem.pk)
            except Exception as e:
                messages.error(request, f'Erro ao salvar: {str(e)}')
        else:
            if not form_valido:
                for field, erros in form.errors.items():
                    messages.error(request, f'Campo "{field}": {erros.as_text()}')
            if not peca_valido:
                messages.error(request, 'Verifique os campos de Peças.')
            if not mo_valido:
                messages.error(request, 'Verifique os campos de Mão de Obra.')
    else:
        form         = OrdemServicoForm(instance=ordem)
        formset_peca = ItemPecaFormSet(instance=ordem, prefix='pecas')
        formset_mo   = ItemMaoObraFormSet(instance=ordem, prefix='mo')

    return render(request, 'ordens/form_ordem.html', {
        'form': form,
        'formset_peca': formset_peca,
        'formset_mo': formset_mo,
        'titulo': f'Editar OS-{pk:05d}',
        'ordem': ordem,
    })


@login_required
def excluir_ordem(request, pk):
    ordem = get_object_or_404(OrdemServico, pk=pk)
    if request.method == 'POST':
        ordem.delete()
        messages.success(request, 'OS excluída.')
        return redirect('lista_ordens')
    return render(request, 'ordens/confirmar_exclusao.html', {'ordem': ordem})


# ── PDF ───────────────────────────────────────────────────────────────────────

@login_required
def imprimir_os_pdf(request, pk):
    ordem = get_object_or_404(
        OrdemServico.objects.select_related('cliente', 'veiculo')
                            .prefetch_related('itens_peca__peca', 'itens_mo__mecanico'),
        pk=pk,
    )
    pdf_bytes = gerar_pdf_os(ordem)
    filename  = f'OS-{ordem.pk:05d}.pdf'
    response  = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


# ── AJAX: veículos por cliente ────────────────────────────────────────────────

@login_required
def veiculos_por_cliente(request):
    cliente_id = request.GET.get('cliente_id')
    veiculos = Veiculo.objects.filter(cliente_id=cliente_id)
    data = [{'id': v.pk, 'descricao': v.descricao, 'placa': v.placa} for v in veiculos]
    return JsonResponse({'veiculos': data})


# ── AJAX: valor da peça ───────────────────────────────────────────────────────

@login_required
def valor_peca(request):
    peca_id = request.GET.get('peca_id')
    try:
        peca = Peca.objects.get(pk=peca_id)
        return JsonResponse({'valor': float(peca.valor_unitario)})
    except Peca.DoesNotExist:
        return JsonResponse({'valor': 0})


# ── AJAX: valor hora do mecânico ──────────────────────────────────────────────

@login_required
def valor_hora_mecanico(request):
    mec_id = request.GET.get('mecanico_id')
    try:
        mec = Mecanico.objects.get(pk=mec_id)
        return JsonResponse({'valor': float(mec.valor_hora)})
    except Mecanico.DoesNotExist:
        return JsonResponse({'valor': 0})


# ── Clientes ──────────────────────────────────────────────────────────────────

@login_required
def lista_clientes(request):
    clientes = Cliente.objects.all()
    return render(request, 'ordens/lista_clientes.html', {'clientes': clientes})


@login_required
def novo_cliente(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            c = form.save()
            messages.success(request, f'Cliente {c.nome} cadastrado!')
            return redirect('lista_clientes')
    else:
        form = ClienteForm()
    return render(request, 'ordens/form_cliente.html', {'form': form, 'titulo': 'Novo Cliente'})


@login_required
def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cliente atualizado!')
            return redirect('lista_clientes')
    else:
        form = ClienteForm(instance=cliente)
    return render(request, 'ordens/form_cliente.html', {'form': form, 'titulo': 'Editar Cliente'})


# ── Veículos ──────────────────────────────────────────────────────────────────

@login_required
def novo_veiculo(request):
    if request.method == 'POST':
        form = VeiculoForm(request.POST)
        if form.is_valid():
            v = form.save()
            messages.success(request, f'Veículo {v.descricao} cadastrado!')
            return redirect('lista_clientes')
    else:
        form = VeiculoForm()
    return render(request, 'ordens/form_veiculo.html', {'form': form, 'titulo': 'Novo Veículo'})


# ── Peças ─────────────────────────────────────────────────────────────────────

@login_required
def lista_pecas(request):
    pecas = Peca.objects.all()
    return render(request, 'ordens/lista_pecas.html', {'pecas': pecas})


@login_required
def nova_peca(request):
    from .forms import PecaForm
    if request.method == 'POST':
        form = PecaForm(request.POST)
        if form.is_valid():
            p = form.save()
            messages.success(request, f'Peça "{p.descricao}" cadastrada!')
            return redirect('lista_pecas')
    else:
        form = PecaForm()
    return render(request, 'ordens/form_peca.html', {'form': form, 'titulo': 'Nova Peça'})


@login_required
def editar_peca(request, pk):
    from .forms import PecaForm
    peca = get_object_or_404(Peca, pk=pk)
    if request.method == 'POST':
        form = PecaForm(request.POST, instance=peca)
        if form.is_valid():
            form.save()
            messages.success(request, 'Peça atualizada!')
            return redirect('lista_pecas')
    else:
        form = PecaForm(instance=peca)
    return render(request, 'ordens/form_peca.html', {'form': form, 'titulo': 'Editar Peça', 'peca': peca})


@login_required
def excluir_peca(request, pk):
    peca = get_object_or_404(Peca, pk=pk)
    if request.method == 'POST':
        peca.delete()
        messages.success(request, 'Peça removida.')
        return redirect('lista_pecas')
    return render(request, 'ordens/confirmar_exclusao_peca.html', {'peca': peca})


# ── Mecânicos ─────────────────────────────────────────────────────────────────

@login_required
def lista_mecanicos(request):
    mecanicos = Mecanico.objects.all()
    return render(request, 'ordens/lista_mecanicos.html', {'mecanicos': mecanicos})


@login_required
def novo_mecanico(request):
    from .forms import MecanicoForm
    if request.method == 'POST':
        form = MecanicoForm(request.POST)
        if form.is_valid():
            m = form.save()
            messages.success(request, f'Mecânico "{m.nome}" cadastrado!')
            return redirect('lista_mecanicos')
    else:
        form = MecanicoForm()
    return render(request, 'ordens/form_mecanico.html', {'form': form, 'titulo': 'Novo Mecânico'})


@login_required
def editar_mecanico(request, pk):
    from .forms import MecanicoForm
    mecanico = get_object_or_404(Mecanico, pk=pk)
    if request.method == 'POST':
        form = MecanicoForm(request.POST, instance=mecanico)
        if form.is_valid():
            form.save()
            messages.success(request, 'Mecânico atualizado!')
            return redirect('lista_mecanicos')
    else:
        form = MecanicoForm(instance=mecanico)
    return render(request, 'ordens/form_mecanico.html', {
        'form': form, 'titulo': 'Editar Mecânico', 'mecanico': mecanico
    })
