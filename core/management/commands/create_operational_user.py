from django.core.management.base import BaseCommand
from core.models import BagianOperasional

class Command(BaseCommand):
    help = 'Create a default operational staff user'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, default='operator', help='Username for operational staff')
        parser.add_argument('--password', type=str, default='operator123', help='Password for operational staff')
        parser.add_argument('--name', type=str, default='Operator Lapangan', help='Full name for operational staff')

    def handle(self, *args, **options):
        username = options['username']
        password = options['password']
        name = options['name']

        # Check if user already exists
        if BagianOperasional.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.WARNING(f'Operational staff with username "{username}" already exists!')
            )
            return

        # Create operational staff
        operational_staff = BagianOperasional.objects.create(
            username=username,
            nama=name,
            password=password,  # Plain text password as specified
            is_active=True
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created operational staff: {name} (username: {username})'
            )
        )