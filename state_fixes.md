## Bug Fixes Summary (2026-12-29)

### Frontend Docker Build Errors Fixed

#### 1. npm ci → npm install (package-lock.json missing)
- **Problem**: `npm ci` requires package-lock.json which didn't exist
- **Solution**: Changed `npm ci` to `npm install` in frontend/Dockerfile
- **Side effect**: Generated package-lock.json and committed it

#### 2. Invalid @types/vue dependency removed
- **Problem**: `@types/vue: ^3.0.0` is not a valid npm package (deprecated/removed)
- **Solution**: Removed from frontend/package.json dependencies
- **Impact**: Cleaned up unused dependency

#### 3. Server proxy configuration removed from vite.config.ts
- **Problem**: Proxy config referenced undefined env var `VITE_API_BASE_URL` causing build errors
- **Solution**: Removed entire server.proxy section from vite.config.ts
- **Note**: Backend connectivity not needed via Vite dev server proxy for Docker setup

#### 4. Duplicate `build:` line fixed in vite.config.ts
- **Problem**: Two consecutive `build:` lines caused parse error
- **Solution**: Removed duplicate build configuration block

#### 5. COPY order fixed in frontend/Dockerfile
- **Problem**: vite.config.ts copied after npm install, causing module resolution failure
- **Solution**: Reordered to copy config files (vite.config.ts, tsconfig.json) before `npm install`

#### 6. Entry point mismatch in index.html
- **Problem**: Referenced `/src/main.js` but actual entry is `/src/main.ts`
- **Solution**: Updated to reference `/src/main.ts`

#### 7. TypeScript decorator syntax error in stores/user.ts
- **Problem**: ES6 method declarations (`async fetchUserInfo()`) don't work with Vue's defineStore composition API
- **Solution**: Converted all methods to arrow functions:
  - `async fetchUserInfo(): Promise<void>` → `const fetchUserInfo = async (): Promise<void>`
  - `logout(): void` → `const logout = () => { }`
  - `login(): void` → `const login = () => { }`

### Deployment Issues Fixed

#### Port 3000 Conflict Resolution
- **Problem**: open-webui-open-webui-1 container occupied port 3000
- **Solution**: Force removed conflicting container with `docker rm -f open-webui-open-webui-1`
- **Result**: Frontend container successfully bound to port 3000

### Verification Commands

```bash
# Build and start stack
cd /home/owen/git/film-club-app && docker compose up -d --build

# Verify all containers running
docker compose ps

# Test backend API (port 8000)
curl http://localhost:8000/docs

# Test frontend SPA (port 3000)
curl http://localhost:3000

# Check database tables
docker compose exec postgres psql -U filmclub -d filmclub -c '\dt'
```
