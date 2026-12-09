import AsyncStorage from '@react-native-async-storage/async-storage';
import axios from 'axios';
import Constants from 'expo-constants';
import { Platform } from 'react-native';

// The website is served by the API itself, so it talks to the address it came
// from. A preview can point at another server with ?api=http://...
function baseUrl() {
  const configured = Constants.expoConfig?.extra?.apiUrl || 'https://apply.martac.org';
  if (Platform.OS !== 'web' || typeof window === 'undefined') return configured;
  const fromUrl = new URLSearchParams(window.location.search).get('api');
  let chosen = fromUrl;
  try {
    if (fromUrl) window.sessionStorage.setItem('dreamjob.api', fromUrl);
    else chosen = window.sessionStorage.getItem('dreamjob.api');
  } catch { /* private mode: the address from this load is enough */ }
  if (chosen) return chosen.replace(/\/$/, '');
  if (window.location.port === '8081') return configured; // "expo start --web"
  return window.location.origin;
}

export const API_URL = baseUrl();
const TOKEN_KEY = 'dreamjob.token';
let token = null;
let onSignedOut = null;

export const http = axios.create({ baseURL: API_URL, timeout: 45000 });

http.interceptors.request.use((config) => {
  if (token) config.headers.Authorization = `Token ${token}`;
  return config;
});

http.interceptors.response.use((res) => res, (error) => {
  if (error.response?.status === 401 && token && !String(error.config?.url || '').includes('/auth/')) {
    token = null;
    AsyncStorage.removeItem(TOKEN_KEY).catch(() => {});
    if (onSignedOut) onSignedOut();
  }
  return Promise.reject(error);
});

export const setSignedOutHandler = (fn) => { onSignedOut = fn; };

export async function loadToken() {
  try { token = await AsyncStorage.getItem(TOKEN_KEY); } catch { token = null; }
  return token;
}

export async function saveToken(value) {
  token = value;
  try {
    if (value) await AsyncStorage.setItem(TOKEN_KEY, value);
    else await AsyncStorage.removeItem(TOKEN_KEY);
  } catch { /* the session still works until the app closes */ }
}

const data = (promise) => promise.then((res) => res.data);
export const api = {
  signIn: (email, password) => data(http.post('/api/auth/sign-in/', { email, password })),
  password: (old, fresh) => data(http.post('/api/auth/password/', { old, new: fresh })),
  me: () => data(http.get('/api/me/')),
  saveMe: (changes) => data(http.patch('/api/me/', changes)),
  hired: (hired, note) => data(http.post('/api/me/hired/', { hired, note })),
  today: () => data(http.get('/api/today/')),
  task: (key, done) => data(http.post('/api/today/task/', { key, done })),
  jobs: (params) => data(http.get('/api/jobs/', { params })),
  job: (id) => data(http.get(`/api/jobs/${id}/`)),
  jobAction: (id, action, body) => data(http.post(`/api/jobs/${id}/${action}/`, body || {})),
  addJob: (body) => data(http.post('/api/jobs/add/', body)),
  searchNow: (replan) => data(http.post('/api/jobs/search/', { replan: !!replan }, { timeout: 280000 })),
  applications: () => data(http.get('/api/applications/')),
  application: (id) => data(http.get(`/api/applications/${id}/`)),
  saveApplication: (id, changes) => data(http.patch(`/api/applications/${id}/`, changes)),
  stage: (id, stage, reason) => data(http.post(`/api/applications/${id}/stage/`, { stage, reason }, { timeout: 150000 })),
  rewritePack: (id) => data(http.post(`/api/applications/${id}/pack/`, { ai: true }, { timeout: 150000 })),
  followup: (id, state) => data(http.post(`/api/followups/${id}/`, { state })),
  practice: () => data(http.get('/api/practice/')),
  nextQuestion: (category, not) => data(http.get('/api/practice/next/', { params: { category, not } })),
  answer: (question, answer, seconds) => data(http.post('/api/practice/answer/', { question, answer, seconds }, { timeout: 200000 })),
  rate: (question, rating, note) => data(http.post('/api/practice/rate/', { question, rating, note })),
  realQuestion: (body) => data(http.post('/api/practice/real/', body)),
  addAssessment: (body) => data(http.post('/api/assessments/', body, { timeout: 150000 })),
  learn: () => data(http.get('/api/learn/')),
  lesson: (number) => data(http.get(`/api/learn/${number}/`)),
  quiz: (number, answers) => data(http.post(`/api/learn/${number}/quiz/`, { answers })),
  // The AI helper on the server can take a minute or two to answer.
  lessonAsk: (number, question) => data(http.post(`/api/learn/${number}/ask/`, { question }, { timeout: 200000 })),
  skill: (track, number) => data(http.get(`/api/learn/stack/${track}/${number}/`)),
  skillQuiz: (track, number, answers) => data(http.post(`/api/learn/stack/${track}/${number}/quiz/`, { answers })),
  skillAsk: (track, number, question) => data(http.post(`/api/learn/stack/${track}/${number}/ask/`, { question }, { timeout: 200000 })),
  messages: () => data(http.get('/api/messages/')),
  testMessage: () => data(http.post('/api/messages/test/')),
};
