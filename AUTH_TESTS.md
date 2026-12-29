# Auth Verification Notes

## Database Password Hash Check (`instance/second.db`)
- Registered `breaktest@example.com` (id `5`) and `breaktest2@example.com` via `POST /auth/register`.
- Queried `users` table with `sqlite3 instance/second.db "SELECT id, email, password_hash, role FROM users;"`.
- Confirmed `password_hash` stores a one-way `pbkdf2:sha256:1000000$...` hash (never the plaintext password).

## Login Verification (`http://127.0.0.1:5005`)
- Correct password -> `200 OK` with `access_token` (`bearer`):
  ```bash
  curl -i -X POST http://127.0.0.1:5005/auth/login -H "Content-Type: application/json" -d '{"email": "breaktest@example.com", "password": "<password>"}'
  ```
- Wrong password -> `401 UNAUTHORIZED` (`{"code": "invalid_credentials", "message": "Invalid email or password."}`):
  ```bash
  curl -i -X POST http://127.0.0.1:5005/auth/login -H "Content-Type: application/json" -d '{"email": "breaktest@example.com", "password": "wrongpassword"}'
  ```

## Why the Hash Can't Be Reversed
`pbkdf2:sha256` is a one-way cryptographic hash (not encryption). Each password uses a random salt and 1,000,000 iterations, preventing rainbow tables and making brute-force guessing slow.
