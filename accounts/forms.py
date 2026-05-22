from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import UserProfile

User = get_user_model()


class SignupForm(UserCreationForm):
    ROLE_CHOICES = (
        (UserProfile.Role.STUDENT, "学生"),
        (UserProfile.Role.TEACHER, "教师"),
    )

    role = forms.ChoiceField(choices=ROLE_CHOICES, label="账户类型")
    email = forms.EmailField(label="邮箱", required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
        labels = {
            "username": "用户名",
            "email": "邮箱",
        }

    def save(self, commit: bool = True):
        user = super().save(commit=commit)
        role = self.cleaned_data["role"]
        if commit:
            UserProfile.objects.create(user=user, role=role)
        return user


class AccountForm(forms.ModelForm):
    """
    账户设置表单：允许用户修改基础账号信息。
    """

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")
        labels = {
            "username": "用户名",
            "first_name": "名",
            "last_name": "姓",
            "email": "邮箱",
        }


class ProfileForm(forms.ModelForm):
    """
    个人资料表单：头像和个人简介。
    """

    class Meta:
        model = UserProfile
        fields = ("avatar", "bio")
        labels = {
            "avatar": "头像",
            "bio": "个人简介",
        }
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "介绍一下你自己吧..."}),
        }
