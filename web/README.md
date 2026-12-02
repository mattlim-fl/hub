# Hub web app

The Hub's views, starting with the brief view. Vite + React + TypeScript. Hosted on Netlify, built from `main` (see `../netlify.toml`). Design and rules: `../docs/spec.md`, "The web app".

```
npm install
npm run dev      # needs .env.local with VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY (publishable key)
npm test
npm run build
```

`.env.local` is ignored by git. The publishable key only identifies the project; every read needs Matt's login.
