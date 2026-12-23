from django import forms


class AssignmentSubmissionForm(forms.Form):
    """
    Student assignment submission form matched to the existing Submission model.

    Note: `Submission.file_path` is a `CharField(max_length=255)` (not a FileField),
    so direct binary uploads are not enabled until media storage is configured.
    """

    submission_text = forms.CharField(
        required=False,
        label='Your Submission',
        widget=forms.Textarea(
            attrs={
                'class': 'lumina-input',
                'rows': 6,
                'placeholder': 'Write your assignment response, summary, or solution notes here...',
            }
        ),
    )
    file_path = forms.CharField(
        required=False,
        max_length=255,
        label='Optional Reference Link / File Path',
        widget=forms.TextInput(
            attrs={
                'class': 'lumina-input',
                'placeholder': 'Optional URL or repository path (direct file upload arrives later)',
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        text = (cleaned.get('submission_text') or '').strip()
        path = (cleaned.get('file_path') or '').strip()
        if not text and not path:
            raise forms.ValidationError(
                'Please enter your submission text or provide an optional reference link/path.'
            )
        return cleaned
