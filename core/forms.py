from django import forms


class ContactForm(forms.Form):
    """
    Validated Contact Us form (no database table per Stage 1/2 approval).
    Uses Lumina LMS styling classes and Django server-side validation.
    """

    TOPIC_CHOICES = (
        ('enrollment', 'Course Enrollment & Syllabus'),
        ('instructor', 'Become an Instructor'),
        ('technical', 'Technical Support'),
        ('general', 'General Inquiry'),
    )

    full_name = forms.CharField(
        max_length=120,
        min_length=2,
        label='Full Name',
        widget=forms.TextInput(
            attrs={
                'class': 'lumina-input',
                'placeholder': 'Your full name',
                'autocomplete': 'name',
            }
        ),
    )
    email = forms.EmailField(
        max_length=254,
        label='Email Address',
        widget=forms.EmailInput(
            attrs={
                'class': 'lumina-input',
                'placeholder': 'you@example.com',
                'autocomplete': 'email',
            }
        ),
    )
    topic = forms.ChoiceField(
        choices=TOPIC_CHOICES,
        label='Topic',
        widget=forms.Select(attrs={'class': 'lumina-input'}),
    )
    message = forms.CharField(
        min_length=10,
        max_length=2000,
        label='Message',
        widget=forms.Textarea(
            attrs={
                'class': 'lumina-input',
                'rows': 4,
                'placeholder': 'Tell us how we can help...',
            }
        ),
    )
