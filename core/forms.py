# Creating a signup form.
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from core.models import Profile


class SignUpForm(UserCreationForm):
    email= forms.EmailField(required=True)
    full_name=forms.CharField(max_length=100)

    class Meta:
        model = User
        fields = ('username','email','full_name','password1','password2')

    def save(self,commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        names = self.cleaned_data['full_name'].split(' ', 1)
        user.first_name = names[0]
        user.last_name = names[1] if len(names) > 1 else ''
        if commit:
            user.save()
            return user

class ProfileForm(forms.ModelForm):
    class Meta:
        model=Profile
        fields=('bio','avatar', 'gender', 'field_of_interest')


# --- EDUSTREAM MIGRATED FORMS ---

from core.models import Channel, PlatformVideo, PlatformNote, TeacherPlaylist, StudentPlaylist, LiveClass, EduSubject, EduTopic


class ChannelForm(forms.ModelForm):
    class Meta:
        model = Channel
        fields = ['name', 'description', 'banner']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your channel name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Tell students about your channel...'}),
            'banner': forms.FileInput(attrs={'class': 'form-control'}),
        }


class PlatformVideoForm(forms.ModelForm):
    # Allow teacher to type a new subject name (auto-created)
    subject_name = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mathematics'})
    )
    topic_name = forms.CharField(
        max_length=200, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Quadratic Equations'})
    )
    playlist = forms.ModelChoiceField(
        queryset=TeacherPlaylist.objects.none(),
        required=False, empty_label='-- No Playlist --',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = PlatformVideo
        fields = ['title', 'description', 'youtube_url', 'video_file', 'thumbnail', 'is_public']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Video title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'youtube_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://youtube.com/watch?v=...'}),
            'video_file': forms.FileInput(attrs={'class': 'form-control'}),
            'thumbnail': forms.FileInput(attrs={'class': 'form-control'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, channel=None, **kwargs):
        super().__init__(*args, **kwargs)
        if channel:
            self.fields['playlist'].queryset = TeacherPlaylist.objects.filter(channel=channel)


class PlatformNoteForm(forms.ModelForm):
    subject_name = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Physics'})
    )
    topic_name = forms.CharField(
        max_length=200, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Thermodynamics'})
    )

    class Meta:
        model = PlatformNote
        fields = ['title', 'description', 'pdf_file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Notes title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'pdf_file': forms.FileInput(attrs={'class': 'form-control'}),
        }


class TeacherPlaylistForm(forms.ModelForm):
    class Meta:
        model = TeacherPlaylist
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Playlist name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class StudentPlaylistForm(forms.ModelForm):
    class Meta:
        model = StudentPlaylist
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Playlist name'})
        }


class LiveClassForm(forms.ModelForm):
    subject_name = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Chemistry'})
    )

    class Meta:
        model = LiveClass
        fields = ['title', 'description', 'meet_link', 'scheduled_at']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Class title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'meet_link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Google Meet / Zoom link'}),
            'scheduled_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        }
