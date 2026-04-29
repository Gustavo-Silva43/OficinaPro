from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet
from .models import OrdemServico, ItemPeca, ItemMaoObra, Cliente, Veiculo, Mecanico, Peca


class ClienteForm(forms.ModelForm):
    class Meta:
        model  = Cliente
        fields = ['nome', 'cpf_cnpj', 'telefone', 'email', 'endereco']
        widgets = {
            'nome':     forms.TextInput(attrs={'class': 'form-control'}),
            'cpf_cnpj': forms.TextInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'email':    forms.EmailInput(attrs={'class': 'form-control'}),
            'endereco': forms.TextInput(attrs={'class': 'form-control'}),
        }


class VeiculoForm(forms.ModelForm):
    class Meta:
        model  = Veiculo
        fields = ['cliente', 'descricao', 'placa', 'chassi', 'ano', 'cor']
        widgets = {
            'cliente':   forms.Select(attrs={'class': 'form-select'}),
            'descricao': forms.TextInput(attrs={'class': 'form-control'}),
            'placa':     forms.TextInput(attrs={'class': 'form-control'}),
            'chassi':    forms.TextInput(attrs={'class': 'form-control'}),
            'ano':       forms.NumberInput(attrs={'class': 'form-control'}),
            'cor':       forms.TextInput(attrs={'class': 'form-control'}),
        }


class MecanicoForm(forms.ModelForm):
    class Meta:
        model  = Mecanico
        fields = ['nome', 'especialidade', 'valor_hora', 'ativo']
        widgets = {
            'nome':          forms.TextInput(attrs={'class': 'form-control'}),
            'especialidade': forms.TextInput(attrs={'class': 'form-control'}),
            'valor_hora':    forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'ativo':         forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PecaForm(forms.ModelForm):
    class Meta:
        model  = Peca
        fields = ['descricao', 'codigo', 'fornecedor', 'valor_unitario', 'estoque']
        widgets = {
            'descricao':      forms.TextInput(attrs={'class': 'form-control'}),
            'codigo':         forms.TextInput(attrs={'class': 'form-control'}),
            'fornecedor':     forms.TextInput(attrs={'class': 'form-control'}),
            'valor_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'estoque':        forms.NumberInput(attrs={'class': 'form-control'}),
        }


class OrdemServicoForm(forms.ModelForm):
    class Meta:
        model  = OrdemServico
        fields = ['cliente', 'veiculo', 'descricao_servico', 'status', 'observacoes', 'data_saida']
        widgets = {
            'cliente':           forms.Select(attrs={'class': 'form-select', 'id': 'id_cliente'}),
            'veiculo':           forms.Select(attrs={'class': 'form-select', 'id': 'id_veiculo'}),
            'descricao_servico': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'status':            forms.Select(attrs={'class': 'form-select'}),
            'observacoes':       forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'data_saida':        forms.DateTimeInput(
                                     attrs={'class': 'form-control', 'type': 'datetime-local'},
                                     format='%Y-%m-%dT%H:%M'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['data_saida'].required = False
        self.fields['veiculo'].queryset = Veiculo.objects.all()


class ItemPecaForm(forms.ModelForm):
    class Meta:
        model  = ItemPeca
        fields = ['peca', 'quantidade', 'valor_unitario']
        widgets = {
            'peca':           forms.Select(attrs={'class': 'form-select peca-select'}),
            'quantidade':     forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'valor_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['peca'].queryset = Peca.objects.all().order_by('descricao')
        self.fields['peca'].required = False
        self.fields['valor_unitario'].required = False


class ItemMaoObraForm(forms.ModelForm):
    class Meta:
        model  = ItemMaoObra
        fields = ['mecanico', 'tipo_servico', 'horas_trabalhadas', 'valor_hora']
        widgets = {
            'mecanico':          forms.Select(attrs={'class': 'form-select mecanico-select'}),
            'tipo_servico':      forms.TextInput(attrs={'class': 'form-control'}),
            'horas_trabalhadas': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5', 'min': '0.5'}),
            'valor_hora':        forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['mecanico'].queryset = Mecanico.objects.filter(ativo=True).order_by('nome')
        self.fields['mecanico'].required = False
        self.fields['tipo_servico'].required = False
        self.fields['horas_trabalhadas'].required = False
        self.fields['valor_hora'].required = False


# ── FormSet base que ignora linhas completamente vazias ──────────────────────

class BaseItemPecaFormSet(BaseInlineFormSet):
    def _should_delete_form(self, form):
        # Considera a linha como "para deletar" se peca não foi selecionada
        peca = form.cleaned_data.get('peca') if hasattr(form, 'cleaned_data') else None
        if not peca:
            return True
        return super()._should_delete_form(form)

    def is_valid(self):
        valid = super().is_valid()
        # Ignora erros em linhas onde a peça não foi preenchida
        for form in self.forms:
            peca = form.data.get(f'{form.prefix}-peca', '')
            if not peca:
                form.errors.clear()
                form._errors = {}
        return True  # Sempre válido — linhas vazias são ignoradas


class BaseItemMaoObraFormSet(BaseInlineFormSet):
    def is_valid(self):
        super().is_valid()
        # Ignora erros em linhas onde o mecânico não foi preenchido
        for form in self.forms:
            mec = form.data.get(f'{form.prefix}-mecanico', '')
            if not mec:
                form.errors.clear()
                form._errors = {}
        return True  # Sempre válido — linhas vazias são ignoradas


# Formsets inline
ItemPecaFormSet = inlineformset_factory(
    OrdemServico, ItemPeca,
    form=ItemPecaForm,
    formset=BaseItemPecaFormSet,
    extra=1, can_delete=True,
    fk_name='ordem',
)

ItemMaoObraFormSet = inlineformset_factory(
    OrdemServico, ItemMaoObra,
    form=ItemMaoObraForm,
    formset=BaseItemMaoObraFormSet,
    extra=1, can_delete=True,
    fk_name='ordem',
)
