# Deployment

## Local development
1. Copy `.env.example` to `.env` and set strong unique secrets.
2. Run `docker compose --env-file .env -f infra/docker-compose.yml up --build -d`.
3. Open the host on port 80. The API is internal to the Compose network.
4. The first account matching `OWNER_EMAIL` becomes owner. Create the first invitation from the Owner Studio after signing in.

## Oracle Cloud Always Free VM
- Create a small Ubuntu VM and restrict ingress to SSH and HTTP/HTTPS.
- Install Docker Engine and the Compose plugin.
- Clone the repository, configure `.env`, and run the Compose command above.
- Point your domain A record at the VM public IP.
- Put Caddy or Nginx with Let's Encrypt in front of the web container for HTTPS; only expose 80/443 publicly. Do not expose PostgreSQL or API ports.
- Configure scheduled encrypted PostgreSQL backups to storage outside the VM and test restoration.
- Use GitHub Actions to test every PR. Deploy only reviewed commits; do not put production secrets in the repository.

## Required production environment
`POSTGRES_PASSWORD`, `JWT_SECRET` (32+ random bytes), `OWNER_EMAIL`, `PUBLIC_APP_URL`, `CORS_ORIGINS`. Set `COOKIE_SECURE=true` when HTTPS is enabled.

## Current limitations
The frontend/API proxy configuration is a starter; confirm routing and TLS with your selected edge proxy. This repo does not provision cloud infrastructure, DNS, a domain, backups, SMTP, or a production secret manager automatically.
