from django.db import migrations


def backfill_roles(apps, schema_editor):
    User = apps.get_model('core', 'User')
    # Existing superusers become super_admin. Others remain learners (default) and unassigned to branch (decision #5).
    User.objects.filter(is_superuser=True).update(role='super_admin', branch=None, is_staff=True)
    User.objects.filter(is_superuser=False).exclude(role='learner').update(role='learner')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0005_branch_roles'),
    ]

    operations = [
        migrations.RunPython(backfill_roles, migrations.RunPython.noop),
    ]
