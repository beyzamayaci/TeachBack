# TeachBack frontend

Dependency-free single-page frontend. API base URL defaults to `http://localhost:8000/api` and can be overridden in the browser console with:

```js
localStorage.setItem('teachback_api', 'https://your-api.example/api')
```

Run the FastAPI backend on port 8000, then serve the repository root (so the design assets are reachable):

```powershell
py -m http.server 5173
```

Open `http://localhost:5173/frontend/`.
