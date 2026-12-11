from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class CheckoutForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        label='Full name',
        widget=forms.TextInput(attrs={'autocomplete': 'name'}),
    )
    phone = forms.CharField(
        max_length=30,
        label='Phone number',
        widget=forms.TextInput(attrs={'autocomplete': 'tel', 'type': 'tel'}),
    )
    address = forms.CharField(
        label='Delivery address',
        widget=forms.Textarea(attrs={'rows': 4, 'autocomplete': 'street-address'}),
    )


class CartQuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=1)
