import React, { useState, useEffect, useMemo } from 'react';
import { 
  LayoutDashboard, 
  Bell, 
  Rss, 
  Inbox, 
  User, 
  LogOut, 
  Plus, 
  Search, 
  Globe, 
  ChevronRight, 
  Trash2, 
  Edit2, 
  CheckCircle2, 
  XCircle,
  Menu,
  X,
  Languages,
  TrendingUp,
  AlertTriangle,
  Newspaper,
  Users
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell,
  LineChart,
  Line
} from 'recharts';
import { motion, AnimatePresence } from 'motion/react';
import { cn } from './lib/utils';
import { View, Alert, RSSSource, Notification, IPTC_CATEGORIES } from './types';

// --- Mock Data ---
const MOCK_ALERTS: Alert[] = Array.from({ length: 12 }).map((_, i) => ({
  id: `alert-${i}`,
  name: `Alert ${i + 1}`,
  keyword: ['AI', 'Climate', 'Economy', 'Tech'][i % 4],
  synonyms: ['Artificial Intelligence', 'Global Warming', 'Finance', 'Innovation'],
  sources: ['CNN', 'Reuters', 'BBC'],
  category: IPTC_CATEGORIES[i % IPTC_CATEGORIES.length],
  status: i % 3 === 0 ? 'inactive' : 'active'
}));

const MOCK_SOURCES: RSSSource[] = [
  { id: '1', name: 'BBC World', url: 'http://feeds.bbci.co.uk/news/world/rss.xml', media: 'BBC', category: 'Politics' },
  { id: '2', name: 'Reuters Tech', url: 'http://feeds.reuters.com/reuters/technologyNews', media: 'Reuters', category: 'Science and Technology' },
  { id: '3', name: 'CNN Politics', url: 'http://rss.cnn.com/rss/cnn_allpolitics.rss', media: 'CNN', category: 'Politics' },
  { id: '4', name: 'NYT Business', url: 'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml', media: 'NYT', category: 'Economy, Business and Finance' },
];

const MOCK_NOTIFICATIONS: Notification[] = Array.from({ length: 15 }).map((_, i) => ({
  id: `notif-${i}`,
  source: ['BBC', 'Reuters', 'CNN', 'NYT'][i % 4],
  timestamp: new Date(Date.now() - i * 3600000).toLocaleString(),
  title: `Breaking News: ${['Global markets react to new policy', 'Breakthrough in quantum computing', 'Climate summit reaches agreement', 'New space exploration mission announced'][i % 4]}`,
  summary: 'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.',
  category: IPTC_CATEGORIES[i % IPTC_CATEGORIES.length]
}));

const WORD_CLOUD_DATA = [
  { text: 'Technology', size: 40, color: '#6366f1' },
  { text: 'AI', size: 35, color: '#8b5cf6' },
  { text: 'Economy', size: 30, color: '#ec4899' },
  { text: 'Climate', size: 28, color: '#10b981' },
  { text: 'Politics', size: 25, color: '#f59e0b' },
  { text: 'Health', size: 22, color: '#ef4444' },
  { text: 'Innovation', size: 20, color: '#3b82f6' },
  { text: 'Energy', size: 18, color: '#14b8a6' },
  { text: 'Future', size: 16, color: '#6366f1' },
  { text: 'Global', size: 14, color: '#8b5cf6' },
];

// --- Components ---

const SidebarItem = ({ icon: Icon, label, active, onClick }: { icon: any, label: string, active: boolean, onClick: () => void }) => (
  <button
    onClick={onClick}
    className={cn(
      "w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 group",
      active 
        ? "bg-indigo-600 text-white shadow-lg shadow-indigo-200" 
        : "text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900"
    )}
  >
    <Icon size={20} className={cn("transition-transform group-hover:scale-110", active ? "text-white" : "text-zinc-400 group-hover:text-zinc-900")} />
    <span className="font-medium">{label}</span>
  </button>
);

const StatCard = ({ label, value, icon: Icon, color }: { label: string, value: string | number, icon: any, color: string }) => (
  <div className="bg-white p-6 rounded-2xl border border-zinc-100 shadow-sm flex items-center justify-between">
    <div>
      <p className="text-sm font-medium text-zinc-500 mb-1">{label}</p>
      <h3 className="text-2xl font-bold text-zinc-900">{value}</h3>
    </div>
    <div className={cn("p-3 rounded-xl", color)}>
      <Icon size={24} className="text-white" />
    </div>
  </div>
);

export default function App() {
  const [view, setView] = useState<View>('dashboard');
  const [lang, setLang] = useState<'ES' | 'EN'>('ES');
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isLoggedIn, setIsLoggedIn] = useState(true); // Default to logged in for demo

  const t = (key: string) => {
    const translations: any = {
      'ES': {
        'dashboard': 'Panel de Mando',
        'alerts': 'Gestión de Alertas',
        'sources': 'Fuentes RSS',
        'inbox': 'Buzón',
        'profile': 'Perfil',
        'login': 'Iniciar Sesión',
        'register': 'Registro',
        'logout': 'Cerrar Sesión',
        'global_metrics': 'Métricas Globales',
        'sources_count': 'Nº de Fuentes',
        'news_count': 'Noticias Totales',
        'alerts_count': 'Alertas Activas',
        'users_count': 'Usuarios',
        'word_cloud': 'Nube de Palabras',
        'news_by_category': 'Noticias por Categoría',
        'alerts_by_category': 'Alertas por Categoría',
        'new_alert': 'Nueva Alerta',
        'edit': 'Editar',
        'delete': 'Borrar',
        'save': 'Guardar',
        'cancel': 'Cancelar',
        'name': 'Nombre',
        'keyword': 'Palabra Clave',
        'synonyms': 'Sinónimos',
        'category': 'Categoría',
        'status': 'Estado',
        'actions': 'Acciones',
        'add_source': 'Añadir Fuente',
        'media': 'Medio',
        'url': 'URL RSS',
        'notifications': 'Notificaciones',
        'organization': 'Organización',
        'email': 'Email',
        'first_name': 'Nombre',
        'last_name': 'Apellidos',
      },
      'EN': {
        'dashboard': 'Dashboard',
        'alerts': 'Alert Management',
        'sources': 'RSS Sources',
        'inbox': 'Inbox',
        'profile': 'Profile',
        'login': 'Login',
        'register': 'Register',
        'logout': 'Logout',
        'global_metrics': 'Global Metrics',
        'sources_count': 'Sources',
        'news_count': 'Total News',
        'alerts_count': 'Active Alerts',
        'users_count': 'Users',
        'word_cloud': 'Word Cloud',
        'news_by_category': 'News by Category',
        'alerts_by_category': 'Alerts by Category',
        'new_alert': 'New Alert',
        'edit': 'Edit',
        'delete': 'Delete',
        'save': 'Save',
        'cancel': 'Cancel',
        'name': 'Name',
        'keyword': 'Keyword',
        'synonyms': 'Synonyms',
        'category': 'Category',
        'status': 'Status',
        'actions': 'Actions',
        'add_source': 'Add Source',
        'media': 'Media',
        'url': 'RSS URL',
        'notifications': 'Notifications',
        'organization': 'Organization',
        'email': 'Email',
        'first_name': 'First Name',
        'last_name': 'Last Name',
      }
    };
    return translations[lang][key] || key;
  };

  if (!isLoggedIn && view !== 'register') {
    return (
      <div className="min-h-screen bg-zinc-50 flex items-center justify-center p-4">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white p-8 rounded-3xl shadow-xl border border-zinc-100 w-full max-w-md"
        >
          <div className="flex flex-col items-center mb-8">
            <div className="bg-indigo-600 p-3 rounded-2xl mb-4">
              <TrendingUp className="text-white" size={32} />
            </div>
            <h1 className="text-3xl font-bold text-zinc-900">NEWSRADAR</h1>
            <p className="text-zinc-500">{t('login')}</p>
          </div>
          <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); setIsLoggedIn(true); setView('dashboard'); }}>
            <div>
              <label className="block text-sm font-medium text-zinc-700 mb-1">{t('email')}</label>
              <input type="email" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none transition-all" placeholder="admin@newsradar.com" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-700 mb-1">Password</label>
              <input type="password" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none transition-all" placeholder="••••••••" required />
            </div>
            <button type="submit" className="w-full bg-indigo-600 text-white py-3 rounded-xl font-semibold hover:bg-indigo-700 transition-colors shadow-lg shadow-indigo-200">
              {t('login')}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-zinc-500">
            Don't have an account? <button onClick={() => setView('register')} className="text-indigo-600 font-semibold">{t('register')}</button>
          </p>
        </motion.div>
      </div>
    );
  }

  if (view === 'register') {
    return (
      <div className="min-h-screen bg-zinc-50 flex items-center justify-center p-4">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white p-8 rounded-3xl shadow-xl border border-zinc-100 w-full max-w-lg"
        >
          <div className="flex flex-col items-center mb-8">
            <div className="bg-indigo-600 p-3 rounded-2xl mb-4">
              <TrendingUp className="text-white" size={32} />
            </div>
            <h1 className="text-3xl font-bold text-zinc-900">NEWSRADAR</h1>
            <p className="text-zinc-500">{t('register')}</p>
          </div>
          <form className="grid grid-cols-1 md:grid-cols-2 gap-4" onSubmit={(e) => { e.preventDefault(); setIsLoggedIn(true); setView('dashboard'); }}>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-zinc-700 mb-1">{t('email')}</label>
              <input type="email" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none transition-all" placeholder="email@example.com" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-700 mb-1">{t('first_name')}</label>
              <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none transition-all" required />
            </div>
            <div>
              <label className="block text-sm font-medium text-zinc-700 mb-1">{t('last_name')}</label>
              <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none transition-all" required />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-zinc-700 mb-1">{t('organization')}</label>
              <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none transition-all" required />
            </div>
            <div className="md:col-span-2">
              <button type="submit" className="w-full bg-indigo-600 text-white py-3 rounded-xl font-semibold hover:bg-indigo-700 transition-colors shadow-lg shadow-indigo-200">
                {t('register')}
              </button>
            </div>
          </form>
          <p className="mt-6 text-center text-sm text-zinc-500">
            Already have an account? <button onClick={() => setView('login')} className="text-indigo-600 font-semibold">{t('login')}</button>
          </p>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-zinc-50 flex">
      {/* Sidebar */}
      <aside className={cn(
        "fixed inset-y-0 left-0 bg-white border-r border-zinc-100 transition-all duration-300 z-50",
        isSidebarOpen ? "w-64" : "w-20"
      )}>
        <div className="p-6 flex items-center gap-3">
          <div className="bg-indigo-600 p-2 rounded-xl shrink-0">
            <TrendingUp className="text-white" size={24} />
          </div>
          {isSidebarOpen && <h1 className="text-xl font-bold text-zinc-900 tracking-tight">NEWSRADAR</h1>}
        </div>

        <nav className="px-4 mt-6 space-y-2">
          <SidebarItem icon={LayoutDashboard} label={isSidebarOpen ? t('dashboard') : ''} active={view === 'dashboard'} onClick={() => setView('dashboard')} />
          <SidebarItem icon={Bell} label={isSidebarOpen ? t('alerts') : ''} active={view === 'alerts'} onClick={() => setView('alerts')} />
          <SidebarItem icon={Rss} label={isSidebarOpen ? t('sources') : ''} active={view === 'sources'} onClick={() => setView('sources')} />
          <SidebarItem icon={Inbox} label={isSidebarOpen ? t('inbox') : ''} active={view === 'inbox'} onClick={() => setView('inbox')} />
          <SidebarItem icon={User} label={isSidebarOpen ? t('profile') : ''} active={view === 'profile'} onClick={() => setView('profile')} />
        </nav>

        <div className="absolute bottom-6 w-full px-4">
          <button 
            onClick={() => setIsLoggedIn(false)}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-zinc-500 hover:bg-red-50 hover:text-red-600 transition-all group"
          >
            <LogOut size={20} className="group-hover:scale-110 transition-transform" />
            {isSidebarOpen && <span className="font-medium">{t('logout')}</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className={cn(
        "flex-1 transition-all duration-300 min-h-screen flex flex-col",
        isSidebarOpen ? "ml-64" : "ml-20"
      )}>
        {/* Header */}
        <header className="h-20 bg-white/80 backdrop-blur-md border-b border-zinc-100 px-8 flex items-center justify-between sticky top-0 z-40">
          <div className="flex items-center gap-4">
            <button onClick={() => setIsSidebarOpen(!isSidebarOpen)} className="p-2 hover:bg-zinc-100 rounded-lg transition-colors">
              {isSidebarOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <h2 className="text-lg font-semibold text-zinc-900">{t(view)}</h2>
          </div>

          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2 bg-zinc-100 p-1 rounded-xl">
              <button 
                onClick={() => setLang('ES')}
                className={cn("px-3 py-1 rounded-lg text-xs font-bold transition-all", lang === 'ES' ? "bg-white text-indigo-600 shadow-sm" : "text-zinc-500")}
              >
                ES
              </button>
              <button 
                onClick={() => setLang('EN')}
                className={cn("px-3 py-1 rounded-lg text-xs font-bold transition-all", lang === 'EN' ? "bg-white text-indigo-600 shadow-sm" : "text-zinc-500")}
              >
                EN
              </button>
            </div>
            
            <div className="flex items-center gap-3 pl-6 border-l border-zinc-100">
              <div className="text-right hidden sm:block">
                <p className="text-sm font-bold text-zinc-900">Admin User</p>
                <p className="text-xs text-zinc-500">Super Admin</p>
              </div>
              <div className="w-10 h-10 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-600 font-bold border-2 border-white shadow-sm">
                AU
              </div>
            </div>
          </div>
        </header>

        {/* View Content */}
        <div className="p-8 flex-1">
          <AnimatePresence mode="wait">
            {view === 'dashboard' && (
              <motion.div 
                key="dashboard"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className="space-y-8"
              >
                {/* Stats Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                  <StatCard label={t('sources_count')} value={MOCK_SOURCES.length} icon={Rss} color="bg-blue-500" />
                  <StatCard label={t('news_count')} value="1,284" icon={Newspaper} color="bg-emerald-500" />
                  <StatCard label={t('alerts_count')} value={MOCK_ALERTS.filter(a => a.status === 'active').length} icon={Bell} color="bg-amber-500" />
                  <StatCard label={t('users_count')} value="42" icon={Users} color="bg-indigo-500" />
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                  {/* Word Cloud */}
                  <div className="lg:col-span-2 bg-white p-8 rounded-3xl border border-zinc-100 shadow-sm">
                    <div className="flex items-center justify-between mb-8">
                      <h3 className="text-lg font-bold text-zinc-900">{t('word_cloud')}</h3>
                      <div className="flex gap-2">
                        <span className="px-3 py-1 bg-indigo-50 text-indigo-600 text-xs font-bold rounded-full">Global</span>
                        <span className="px-3 py-1 bg-zinc-50 text-zinc-500 text-xs font-bold rounded-full">Tech</span>
                      </div>
                    </div>
                    <div className="h-[300px] flex flex-wrap items-center justify-center gap-4 p-4">
                      {WORD_CLOUD_DATA.map((word, i) => (
                        <motion.span
                          key={i}
                          initial={{ scale: 0 }}
                          animate={{ scale: 1 }}
                          transition={{ delay: i * 0.05 }}
                          style={{ 
                            fontSize: `${word.size}px`, 
                            color: word.color,
                            fontWeight: word.size > 25 ? 'bold' : 'normal'
                          }}
                          className="word-cloud-text inline-block"
                        >
                          {word.text}
                        </motion.span>
                      ))}
                    </div>
                  </div>

                  {/* News by Category */}
                  <div className="bg-white p-8 rounded-3xl border border-zinc-100 shadow-sm">
                    <h3 className="text-lg font-bold text-zinc-900 mb-8">{t('news_by_category')}</h3>
                    <div className="h-[300px]">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={[
                              { name: 'Politics', value: 400 },
                              { name: 'Tech', value: 300 },
                              { name: 'Economy', value: 300 },
                              { name: 'Health', value: 200 },
                            ]}
                            cx="50%"
                            cy="50%"
                            innerRadius={60}
                            outerRadius={80}
                            paddingAngle={5}
                            dataKey="value"
                          >
                            <Cell fill="#6366f1" />
                            <Cell fill="#10b981" />
                            <Cell fill="#f59e0b" />
                            <Cell fill="#ef4444" />
                          </Pie>
                          <Tooltip />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="mt-4 space-y-2">
                      {[
                        { name: 'Politics', color: 'bg-indigo-500' },
                        { name: 'Tech', color: 'bg-emerald-500' },
                        { name: 'Economy', color: 'bg-amber-500' },
                        { name: 'Health', color: 'bg-red-500' },
                      ].map((cat, i) => (
                        <div key={i} className="flex items-center justify-between text-sm">
                          <div className="flex items-center gap-2">
                            <div className={cn("w-3 h-3 rounded-full", cat.color)} />
                            <span className="text-zinc-600">{cat.name}</span>
                          </div>
                          <span className="font-bold text-zinc-900">{[40, 30, 30, 20][i]}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Alerts by Category Chart */}
                <div className="bg-white p-8 rounded-3xl border border-zinc-100 shadow-sm">
                  <h3 className="text-lg font-bold text-zinc-900 mb-8">{t('alerts_by_category')}</h3>
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={[
                        { name: 'Politics', alerts: 12 },
                        { name: 'Tech', alerts: 19 },
                        { name: 'Economy', alerts: 15 },
                        { name: 'Health', alerts: 8 },
                        { name: 'Sports', alerts: 5 },
                        { name: 'Science', alerts: 14 },
                      ]}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f4f4f5" />
                        <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#71717a', fontSize: 12 }} />
                        <YAxis axisLine={false} tickLine={false} tick={{ fill: '#71717a', fontSize: 12 }} />
                        <Tooltip cursor={{ fill: '#f8fafc' }} contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }} />
                        <Bar dataKey="alerts" fill="#6366f1" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </motion.div>
            )}

            {view === 'alerts' && (
              <motion.div 
                key="alerts"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-8"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-2xl font-bold text-zinc-900">{t('alerts')}</h3>
                    <p className="text-zinc-500">Manage your news monitoring keywords</p>
                  </div>
                  <button className="flex items-center gap-2 bg-indigo-600 text-white px-6 py-3 rounded-xl font-bold hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-200">
                    <Plus size={20} />
                    {t('new_alert')}
                  </button>
                </div>

                {/* Alert Form (Simplified for UI) */}
                <div className="bg-white p-8 rounded-3xl border border-zinc-100 shadow-sm">
                  <h4 className="text-lg font-bold text-zinc-900 mb-6">Create New Alert</h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-zinc-700">{t('name')}</label>
                      <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" placeholder="e.g. AI Innovation" />
                    </div>
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-zinc-700">{t('keyword')}</label>
                      <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" placeholder="e.g. GPT-4" />
                    </div>
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-zinc-700">{t('category')}</label>
                      <select className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none">
                        {IPTC_CATEGORIES.map(cat => <option key={cat} value={cat}>{cat}</option>)}
                      </select>
                    </div>
                    <div className="md:col-span-2 lg:col-span-3 space-y-1">
                      <label className="text-sm font-medium text-zinc-700">{t('synonyms')}</label>
                      <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" placeholder="Comma separated synonyms..." />
                    </div>
                  </div>
                  <div className="mt-6 flex justify-end gap-4">
                    <button className="px-6 py-2 text-zinc-500 font-bold hover:bg-zinc-50 rounded-xl transition-colors">{t('cancel')}</button>
                    <button className="px-6 py-2 bg-indigo-600 text-white font-bold rounded-xl hover:bg-indigo-700 transition-colors">{t('save')}</button>
                  </div>
                </div>

                {/* Alerts Table */}
                <div className="bg-white rounded-3xl border border-zinc-100 shadow-sm overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="w-full text-left">
                      <thead>
                        <tr className="bg-zinc-50 border-b border-zinc-100">
                          <th className="px-6 py-4 text-xs font-bold text-zinc-500 uppercase tracking-wider">{t('name')}</th>
                          <th className="px-6 py-4 text-xs font-bold text-zinc-500 uppercase tracking-wider">{t('keyword')}</th>
                          <th className="px-6 py-4 text-xs font-bold text-zinc-500 uppercase tracking-wider">{t('category')}</th>
                          <th className="px-6 py-4 text-xs font-bold text-zinc-500 uppercase tracking-wider">{t('status')}</th>
                          <th className="px-6 py-4 text-xs font-bold text-zinc-500 uppercase tracking-wider text-right">{t('actions')}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-100">
                        {MOCK_ALERTS.map((alert) => (
                          <tr key={alert.id} className="hover:bg-zinc-50/50 transition-colors">
                            <td className="px-6 py-4">
                              <span className="font-bold text-zinc-900">{alert.name}</span>
                            </td>
                            <td className="px-6 py-4">
                              <span className="px-2 py-1 bg-indigo-50 text-indigo-600 text-xs font-bold rounded-lg">{alert.keyword}</span>
                            </td>
                            <td className="px-6 py-4">
                              <span className="text-sm text-zinc-600">{alert.category}</span>
                            </td>
                            <td className="px-6 py-4">
                              <div className="flex items-center gap-2">
                                {alert.status === 'active' ? (
                                  <><CheckCircle2 size={16} className="text-emerald-500" /> <span className="text-sm text-emerald-600 font-medium">Active</span></>
                                ) : (
                                  <><XCircle size={16} className="text-zinc-400" /> <span className="text-sm text-zinc-400 font-medium">Inactive</span></>
                                )}
                              </div>
                            </td>
                            <td className="px-6 py-4 text-right">
                              <div className="flex items-center justify-end gap-2">
                                <button className="p-2 text-zinc-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg transition-all"><Edit2 size={16} /></button>
                                <button className="p-2 text-zinc-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all"><Trash2 size={16} /></button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </motion.div>
            )}

            {view === 'sources' && (
              <motion.div 
                key="sources"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-8"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-2xl font-bold text-zinc-900">{t('sources')}</h3>
                    <p className="text-zinc-500">Manage your RSS feed connections</p>
                  </div>
                  <button className="flex items-center gap-2 bg-indigo-600 text-white px-6 py-3 rounded-xl font-bold hover:bg-indigo-700 transition-all shadow-lg shadow-indigo-200">
                    <Plus size={20} />
                    {t('add_source')}
                  </button>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                  {/* Add Source Form */}
                  <div className="bg-white p-8 rounded-3xl border border-zinc-100 shadow-sm h-fit">
                    <h4 className="text-lg font-bold text-zinc-900 mb-6">Add New RSS Feed</h4>
                    <div className="space-y-4">
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('name')}</label>
                        <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" placeholder="Feed Name" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('media')}</label>
                        <input type="text" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" placeholder="Media House" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('url')}</label>
                        <input type="url" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" placeholder="https://..." />
                      </div>
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('category')}</label>
                        <select className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none">
                          {IPTC_CATEGORIES.map(cat => <option key={cat} value={cat}>{cat}</option>)}
                        </select>
                      </div>
                      <button className="w-full bg-indigo-600 text-white py-3 rounded-xl font-bold hover:bg-indigo-700 transition-colors mt-4">
                        {t('add_source')}
                      </button>
                    </div>
                  </div>

                  {/* Sources List */}
                  <div className="lg:col-span-2 space-y-4">
                    {MOCK_SOURCES.map(source => (
                      <div key={source.id} className="bg-white p-6 rounded-3xl border border-zinc-100 shadow-sm flex items-center justify-between group hover:border-indigo-200 transition-all">
                        <div className="flex items-center gap-4">
                          <div className="bg-zinc-100 p-3 rounded-2xl group-hover:bg-indigo-50 transition-colors">
                            <Globe className="text-zinc-400 group-hover:text-indigo-600" size={24} />
                          </div>
                          <div>
                            <h4 className="font-bold text-zinc-900">{source.name}</h4>
                            <p className="text-xs text-zinc-500 font-mono truncate max-w-[200px]">{source.url}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-6">
                          <div className="text-right hidden sm:block">
                            <span className="text-xs font-bold text-indigo-600 bg-indigo-50 px-2 py-1 rounded-lg">{source.media}</span>
                            <p className="text-xs text-zinc-400 mt-1">{source.category}</p>
                          </div>
                          <div className="flex gap-2">
                            <button className="p-2 text-zinc-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg transition-all"><Edit2 size={16} /></button>
                            <button className="p-2 text-zinc-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all"><Trash2 size={16} /></button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </motion.div>
            )}

            {view === 'inbox' && (
              <motion.div 
                key="inbox"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-8"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-2xl font-bold text-zinc-900">{t('notifications')}</h3>
                    <p className="text-zinc-500">Latest news alerts from your monitored sources</p>
                  </div>
                  <div className="flex gap-2">
                    <div className="relative">
                      <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" size={18} />
                      <input type="text" className="pl-10 pr-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none w-64" placeholder="Search alerts..." />
                    </div>
                  </div>
                </div>

                <div className="space-y-4">
                  {MOCK_NOTIFICATIONS.map(notif => (
                    <motion.div 
                      key={notif.id}
                      layout
                      className="bg-white p-6 rounded-3xl border border-zinc-100 shadow-sm hover:shadow-md transition-all cursor-pointer group"
                    >
                      <div className="flex items-start justify-between mb-4">
                        <div className="flex items-center gap-3">
                          <div className="bg-indigo-50 p-2 rounded-xl">
                            <Bell className="text-indigo-600" size={20} />
                          </div>
                          <div>
                            <span className="text-xs font-bold text-indigo-600 uppercase tracking-wider">{notif.source}</span>
                            <p className="text-xs text-zinc-400">{notif.timestamp}</p>
                          </div>
                        </div>
                        <span className="px-3 py-1 bg-zinc-100 text-zinc-600 text-[10px] font-bold rounded-full uppercase tracking-widest">{notif.category}</span>
                      </div>
                      <h4 className="text-lg font-bold text-zinc-900 mb-2 group-hover:text-indigo-600 transition-colors">{notif.title}</h4>
                      <p className="text-zinc-600 text-sm leading-relaxed">{notif.summary}</p>
                      <div className="mt-4 pt-4 border-t border-zinc-50 flex justify-end">
                        <button className="text-indigo-600 text-sm font-bold flex items-center gap-1 hover:gap-2 transition-all">
                          Read Full Article <ChevronRight size={16} />
                        </button>
                      </div>
                    </motion.div>
                  ))}
                </div>
              </motion.div>
            )}

            {view === 'profile' && (
              <motion.div 
                key="profile"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="max-w-2xl mx-auto"
              >
                <div className="bg-white rounded-3xl border border-zinc-100 shadow-sm overflow-hidden">
                  <div className="h-32 bg-indigo-600 relative">
                    <div className="absolute -bottom-12 left-8">
                      <div className="w-24 h-24 rounded-3xl bg-white p-1 shadow-lg">
                        <div className="w-full h-full rounded-2xl bg-indigo-100 flex items-center justify-center text-indigo-600 text-3xl font-bold">
                          AU
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="pt-16 p-8 space-y-8">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="text-2xl font-bold text-zinc-900">Admin User</h3>
                        <p className="text-zinc-500">Super Admin • newsradar.com</p>
                      </div>
                      <button className="px-6 py-2 bg-indigo-600 text-white font-bold rounded-xl hover:bg-indigo-700 transition-colors">
                        {t('save')}
                      </button>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('first_name')}</label>
                        <input type="text" defaultValue="Admin" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('last_name')}</label>
                        <input type="text" defaultValue="User" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('email')}</label>
                        <input type="email" defaultValue="admin@newsradar.com" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" />
                      </div>
                      <div className="space-y-1">
                        <label className="text-sm font-medium text-zinc-700">{t('organization')}</label>
                        <input type="text" defaultValue="NEWSRADAR Org" className="w-full px-4 py-2 rounded-xl border border-zinc-200 focus:ring-2 focus:ring-indigo-500 outline-none" />
                      </div>
                    </div>

                    <div className="pt-8 border-t border-zinc-100">
                      <h4 className="text-sm font-bold text-zinc-900 mb-4 uppercase tracking-wider">Security</h4>
                      <button className="text-indigo-600 font-bold text-sm hover:underline">Change Password</button>
                    </div>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </main>
    </div>
  );
}
