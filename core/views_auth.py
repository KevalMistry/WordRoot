from django.contrib.auth.views import LoginView
from django.urls import reverse


class RoleBasedLoginView(LoginView):
    template_name = 'login_modal.html'
    redirect_authenticated_user = True

    def _role_default_url(self):
        user = self.request.user
        if not user.is_authenticated:
            return '/'
        role = getattr(user, 'role', None)
        if user.is_superuser or role == getattr(user.Role, 'SUPER_ADMIN', 'super_admin'):
            return reverse('product_dashboard')
        if role == getattr(user.Role, 'BRANCH_ADMIN', 'branch_admin'):
            return reverse('branch_dashboard')
        if role == getattr(user.Role, 'MARKETING', 'marketing'):
            return reverse('marketing_leads')
        return '/'

    def get_default_redirect_url(self):
        return self._role_default_url()

    def get_success_url(self):
        redirect_to = self.get_redirect_url()
        if redirect_to:
            return redirect_to
        return self._role_default_url()
