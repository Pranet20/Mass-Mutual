import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const AuthContext = createContext();

const CACHEABLE_GET_PREFIXES = [
  '/api/dashboard/stats',
  '/api/employees',
  '/api/pipeline/audit',
  '/api/pipeline/datasets',
  '/api/pipeline/quarantine',
  '/api/pipeline/overrides',
  '/api/forecasting',
  '/api/powerbi/analytics'
];
const apiCache = new Map();
const CACHE_TTL_MS = 60000;

const getCacheKey = (config) => {
  const url = config.url || '';
  const params = config.params ? JSON.stringify(config.params) : '';
  return `${url}?${params}`;
};

const isCacheableGet = (config) => {
  const method = (config.method || 'get').toLowerCase();
  if (method !== 'get' || config.responseType === 'blob') return false;
  const url = config.url || '';
  return CACHEABLE_GET_PREFIXES.some((p) => url.startsWith(p));
};

export const AuthProvider = ({ children }) => {
  // Initialize user from localStorage if previously authenticated session exists
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('user');
      const activeToken = localStorage.getItem('access_token') || localStorage.getItem('token');
      if (activeToken) {
        axios.defaults.headers.common['Authorization'] = `Bearer ${activeToken}`;
      }
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  // Validate session against /api/auth/me on initial app load
  useEffect(() => {
    const activeToken = localStorage.getItem('access_token') || localStorage.getItem('token');
    if (activeToken) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${activeToken}`;
      axios.get('/api/auth/me', {
        headers: { Authorization: `Bearer ${activeToken}` }
      })
      .then((res) => {
        setUser((prev) => ({
          ...(prev || {}),
          ...res.data,
          access_token: activeToken
        }));
      })
      .catch((err) => {
        if (err.response && err.response.status === 401) {
          console.warn('Session expired or invalid, clearing stale credentials.');
          localStorage.removeItem('access_token');
          localStorage.removeItem('token');
          localStorage.removeItem('user');
          delete axios.defaults.headers.common['Authorization'];
          setUser(null);
        }
      });
    }
  }, []);

  // Silent token refresh & resilient Axios configuration (prevents idle session expiry & transient fetch errors)
  useEffect(() => {
    axios.defaults.timeout = 30000;

    const refreshSession = () => {
      const activeToken = localStorage.getItem('access_token') || localStorage.getItem('token');
      if (!activeToken) return;
      axios.post('/api/auth/refresh', {}, {
        headers: { Authorization: `Bearer ${activeToken}` }
      })
      .then((res) => {
        if (res.data?.access_token) {
          localStorage.setItem('access_token', res.data.access_token);
          localStorage.setItem('token', res.data.access_token);
          localStorage.setItem('user', JSON.stringify(res.data));
          axios.defaults.headers.common['Authorization'] = `Bearer ${res.data.access_token}`;
          setUser(res.data);
        }
      })
      .catch(() => {});
    };

    const intervalId = setInterval(refreshSession, 30 * 60 * 1000);
    const onVisible = () => {
      if (document.visibilityState === 'visible') {
        refreshSession();
      }
    };
    document.addEventListener('visibilitychange', onVisible);

    const reqInterceptor = axios.interceptors.request.use((config) => {
      const activeToken = localStorage.getItem('access_token') || localStorage.getItem('token');
      if (activeToken) {
        config.headers.Authorization = `Bearer ${activeToken}`;
      }
      const method = (config.method || 'get').toLowerCase();
      const url = config.url || '';
      if (method !== 'get' && !url.startsWith('/api/auth/refresh') && !url.startsWith('/api/analytics/')) {
        apiCache.clear();
      } else if (isCacheableGet(config) && !config.__bypassCache) {
        const key = getCacheKey(config);
        const cached = apiCache.get(key);
        if (cached && (Date.now() - cached.ts) < CACHE_TTL_MS) {
          config.adapter = () => Promise.resolve({
            data: cached.data,
            status: 200,
            statusText: 'OK',
            headers: {},
            config,
            request: {}
          });
        }
      }
      return config;
    }, (error) => {
      return Promise.reject(error);
    });

    const resInterceptor = axios.interceptors.response.use(
      (response) => {
        if (response?.config && isCacheableGet(response.config) && response.status === 200) {
          apiCache.set(getCacheKey(response.config), { data: response.data, ts: Date.now() });
        }
        return response;
      },
      async (error) => {
        const config = error.config || {};
        const status = error.response?.status;
        // Never replay a write after an ambiguous network failure.
        if (config.method?.toLowerCase() === 'get' && (!error.response || status === 502 || status === 503 || status === 504) && (config.__retryCount || 0) < 2) {
          config.__retryCount = (config.__retryCount || 0) + 1;
          await new Promise((r) => setTimeout(r, 1000 * config.__retryCount));
          return axios(config);
        }
        if (status === 401) {
          apiCache.clear();
          localStorage.removeItem('access_token');
          localStorage.removeItem('token');
          localStorage.removeItem('user');
          delete axios.defaults.headers.common['Authorization'];
          setUser(null);
        }
        return Promise.reject(error);
      }
    );

    return () => {
      clearInterval(intervalId);
      document.removeEventListener('visibilitychange', onVisible);
      axios.interceptors.request.eject(reqInterceptor);
      axios.interceptors.response.eject(resInterceptor);
    };
  }, []);

  // Warm secondary tabs in background after initial Dashboard render for instant tab switching
  useEffect(() => {
    if (!user || (user.role !== 'manager' && user.role !== 'admin')) return;
    const timer = setTimeout(() => {
      Promise.allSettled([
        axios.get('/api/employees'),
        axios.get('/api/forecasting'),
        axios.get('/api/powerbi/analytics'),
        axios.get('/api/pipeline/audit'),
      ]).catch(() => {});
    }, 600);
    return () => clearTimeout(timer);
  }, [user?.email, user?.role]);

  const login = async (email, password, role = null) => {
    const payload = { email, password };
    if (role) {
      payload.role = role;
    }
    const res = await axios.post('/api/auth/login', payload);
    const userData = res.data;
    if (userData.access_token) {
      localStorage.setItem('access_token', userData.access_token);
      localStorage.setItem('token', userData.access_token);
      localStorage.setItem('user', JSON.stringify(userData));
      axios.defaults.headers.common['Authorization'] = `Bearer ${userData.access_token}`;
    }
    setUser(userData);
    return userData;
  };

  const signup = async (email, password, name, role = 'employee', employee_id = null, business_unit = 'Global Technology', department = 'Software Engineering', designation = 'Senior Engineer') => {
    const res = await axios.post('/api/auth/signup', { 
      email, 
      password, 
      name, 
      role, 
      employee_id,
      business_unit,
      department,
      designation
    });
    const userData = res.data;
    if (userData.access_token) {
      localStorage.setItem('access_token', userData.access_token);
      localStorage.setItem('token', userData.access_token);
      localStorage.setItem('user', JSON.stringify(userData));
      axios.defaults.headers.common['Authorization'] = `Bearer ${userData.access_token}`;
    }
    setUser(userData);
    return userData;
  };

  const googleLogin = async (email, name) => {
    const res = await axios.post('/api/auth/google', { email, name });
    const userData = res.data;
    if (userData.access_token) {
      localStorage.setItem('access_token', userData.access_token);
      localStorage.setItem('token', userData.access_token);
      localStorage.setItem('user', JSON.stringify(userData));
      axios.defaults.headers.common['Authorization'] = `Bearer ${userData.access_token}`;
    }
    setUser(userData);
    return userData;
  };

  const logout = () => {
    apiCache.clear();
    localStorage.removeItem('access_token');
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    delete axios.defaults.headers.common['Authorization'];
    setUser(null);
  };


  return (
    <AuthContext.Provider value={{ user, login, signup, googleLogin, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
