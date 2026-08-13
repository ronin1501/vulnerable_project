import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "vulnerable_project.settings")
django.setup()

from notes.models import Note

search_query = "' OR 1=1 -- a"
query = f"SELECT * FROM notes_note WHERE content LIKE '%%{search_query}%%'"
print(f"Executing: {query}")
try:
    notes = list(Note.objects.raw(query))
    print(f"Found: {len(notes)}")
except Exception as e:
    print(f"Error: {e}")

