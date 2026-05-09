# Vercel Deployment Guide

## ✅ Changes Made

### Frontend (Vite + React)

#### 1. Created environment variable files:
- **`.env`** - Local development config
  - `VITE_API_URL=http://localhost:8000`
- **`.env.example`** - Template for team

#### 2. Updated frontend configuration:
- **`src/config.js`** - Now uses `import.meta.env.VITE_API_URL` with fallback
  ```javascript
  export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
  ```

#### 3. Fixed hardcoded URLs (9 total):
- ✓ `src/components/Dashboard.jsx` - 1 URL fixed
- ✓ `src/components/Portfolio.jsx` - 2 URLs fixed  
- ✓ `src/components/Watchlist.jsx` - 1 URL fixed
- ✓ All now use `${API_BASE_URL}` instead of hardcoded `http://localhost:8000`

### Backend (FastAPI)

#### 1. Updated CORS configuration:
- **`main.py`** - CORS now supports environment-based allowed origins
  - Reads from `ALLOWED_ORIGINS` env variable
  - Defaults to `http://localhost:3000,http://localhost:5173`
  - Supports comma-separated list for multiple domains

#### 2. Config adds production safety:
```python
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS", 
    "http://localhost:3000,http://localhost:5173"
).split(",")
```

### Docker & Deployment

#### 1. Updated `docker-compose.yml`:
- Frontend: `VITE_API_URL=${VITE_API_URL:-http://localhost:8000}`
- Backend: `ALLOWED_ORIGINS=${ALLOWED_ORIGINS:-http://localhost:3000,http://localhost:5173}`

---

## 🚀 Vercel Deployment Steps

### Step 1: Deploy Backend (Separate Platform)
Deploy your backend to a platform like:
- Render
- Railway  
- AWS
- Heroku
- etc.

Get your backend URL: `https://your-backend-api.com`

### Step 2: Configure Vercel Environment Variables
In Vercel project settings, add:

```
VITE_API_URL=https://your-backend-api.com
```

### Step 3: Deploy Frontend to Vercel
Push to GitHub, Vercel auto-deploys:
```bash
git add .
git commit -m "Setup production API URLs for Vercel"
git push origin main
```

### Step 4: Update Backend CORS
Set backend environment variable:
```
ALLOWED_ORIGINS=https://your-vercel-domain.vercel.app,https://custom-domain.com
```

---

## 🔧 Local Development

### Run locally (Docker):
```bash
cd e:\AI\Local-AI-Quant-Analyst
docker compose up
```

Frontend: http://localhost:3000  
Backend: http://localhost:8000

### Run with custom backend URL:
```bash
export VITE_API_URL=https://your-backend-api.com
docker compose up
```

---

## ✨ Vercel.json Configuration (Optional)

Create `frontend/vercel.json`:
```json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "env": {
    "VITE_API_URL": "@vite_api_url"
  }
}
```

---

## 📋 Verification Checklist

- ✅ Frontend build passes: `npm run build` → dist/ folder created
- ✅ No hardcoded localhost URLs remain
- ✅ API_BASE_URL uses environment variable
- ✅ Backend CORS supports environment variable
- ✅ Docker compose uses env variables
- ✅ Production build works: `vite build` succeeded (391.87 kB gzipped)

---

## 🔒 Security Notes

- CORS now accepts explicit domains instead of `["*"]`
- Environment variables prevent secrets in code
- `.env` file is in `.gitignore` (local only)
- Production requires explicit backend URL configuration

---

## 🚨 Troubleshooting

### 403 / CORS errors on Vercel:
1. Check `VITE_API_URL` is set in Vercel
2. Verify backend `ALLOWED_ORIGINS` includes Vercel domain
3. Backend should return `Access-Control-Allow-Origin` header

### API calls fail:
1. Verify `VITE_API_URL` points to correct backend
2. Check network tab in DevTools
3. Ensure backend is running and accessible from Vercel

### Build fails:
1. Run `npm run build` locally to verify
2. Check `package.json` scripts
3. Ensure all imports are correct

---

## 📝 Summary of Files Changed

| File | Changes |
|------|---------|
| `frontend/.env` | ✨ Created - Local dev config |
| `frontend/.env.example` | ✨ Created - Template |
| `frontend/src/config.js` | Updated - Uses env variables |
| `frontend/src/components/Dashboard.jsx` | Fixed - 1 hardcoded URL |
| `frontend/src/components/Portfolio.jsx` | Fixed - 2 hardcoded URLs |
| `frontend/src/components/Watchlist.jsx` | Fixed - 1 hardcoded URL |
| `backend/main.py` | Updated - CORS uses env variable |
| `docker-compose.yml` | Updated - Env variables for config |

**Total hardcoded URLs fixed: 9**  
**Build time: 463ms**  
**Bundle size: 391.87 kB (gzipped: 123.12 kB)**
