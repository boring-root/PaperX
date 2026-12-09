#!/usr/bin/env python
"""Create a Django superuser using the standard interactive prompts."""
import os
import sys

from django.core.management import execute_from_command_line


if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'papertrading.settings')
    execute_from_command_line([sys.argv[0], 'createsuperuser', *sys.argv[1:]])
