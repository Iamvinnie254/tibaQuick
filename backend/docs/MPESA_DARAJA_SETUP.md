# Daraja setup

Create a Safaricom Daraja developer account and sandbox app, then set `MPESA_ENVIRONMENT=sandbox`, consumer key/secret, shortcode and passkey in the backend environment file. Configure a public HTTPS callback ending in `/api/v1/payments/mpesa/callback/`. The callback must be reachable by Safaricom; local-only callback URLs cannot receive production callbacks. Run mocked tests with `python manage.py test apps.payments` without real credentials.

Set `MPESA_ENVIRONMENT=production` only after receiving production credentials and validating the HTTPS callback. Never put credentials in mobile Expo environment variables or commit them. Missing values disable initiation with a clear server error. Set monitoring, secret rotation, backups and restricted host access before launch.
