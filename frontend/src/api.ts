import axios from 'axios'

const api = axios.create()

api.interceptors.request.use((config) => {
  const key = localStorage.getItem('ugc_api_key') || 'ugc-dev-key-change-me'
  config.headers = config.headers || {}
  config.headers['X-API-Key'] = key
  return config
})

export default api
