# Переезд на Cloudflare Pages

Репозиторий уже готов: сборка (`python3 build.py` → папка `dist`), вход в админку через GitHub
(`functions/api/auth.js`, `functions/api/callback.js`) и автоматическая подмена адресов в `admin/config.yml`
при сборке на Cloudflare (переменная `CF_PAGES`). На Netlify всё продолжает работать как раньше.

## Что нужно сделать (один раз, ~15 минут)

1. **Создать проект.** dash.cloudflare.com → Workers & Pages → Create → Pages → Connect to Git →
   репозиторий `YanBalitski/portfolio`. Настройки сборки:
   - Production branch: `main`
   - Build command: `python3 build.py`
   - Build output directory: `dist`
   - Variables: `SITE_URL` = адрес сайта, например `https://yan-balitski-portfolio.pages.dev`
     (потом заменить на свой домен, когда он будет)
2. **Приложение GitHub для входа в админку.** GitHub → Settings → Developer settings → OAuth Apps → New:
   - Homepage URL: `SITE_URL`
   - Authorization callback URL: `SITE_URL/api/callback`
   - Скопировать Client ID, нажать Generate a new client secret.
   - В Cloudflare: проект → Settings → Variables and secrets → добавить `GITHUB_CLIENT_ID` и
     `GITHUB_CLIENT_SECRET` (secret), затем Retry deployment.
3. **Закрыть сайт от посторонних.** Zero Trust → Access → Applications → Add → Self-hosted:
   домен проекта (`*.pages.dev` адрес сайта), политика Allow → Emails: нужные почты, вход по одноразовому коду.
   (Либо в проекте: Settings → General → Access policy → Enable.)
4. **Проверить:** сайт открывается после входа по коду, `/admin` пускает через GitHub, правка в админке
   создаёт коммит в `main` и сайт пересобирается.
5. Когда всё работает, на Netlify сайт можно удалить или остановить.

## Свой домен
Cloudflare → проект → Custom domains → Add (например `yanbalitski.design`), затем обновить `SITE_URL`
и callback-адрес в приложении GitHub.
