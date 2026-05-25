# BookMyEvent Deployment Checklist

## Local WAMP Development

1. Start WAMP Server.
2. Confirm MySQL is running.
3. Confirm the database exists in phpMyAdmin.
4. Run:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

## Production Preparation

1. Set environment variables from `.env.example` in your hosting platform.
2. Use `DJANGO_DEBUG=False`.
3. Use a strong `DJANGO_SECRET_KEY`.
4. Set `DJANGO_ALLOWED_HOSTS` to your real domain names.
5. Set `DJANGO_CSRF_TRUSTED_ORIGINS` to your HTTPS origins.
6. Use HTTPS before enabling HSTS preload.
7. Run:

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
```

## Notes

- Do not commit real secrets.
- Do not serve user-uploaded media with Django in production.
- Use your web server or hosting storage for static and media files.
- Keep database backups before migrations.
