// Production: set VITE_API_URL (e.g. https://your-backend.onrender.com) in Netlify env.
// If unset, requests go to same-origin and should be proxied by netlify.toml redirects.
export const API_URL = import.meta.env.VITE_API_URL || ''
