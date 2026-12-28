import { useCallback, useEffect, useState } from 'react';
import type { ThemeMode, UiLang } from '../types/audit';

export function useThemeAndLang() {
  const [theme, setTheme] = useState<ThemeMode>(() => {
    const saved = localStorage.getItem('refcheck_theme');
    return saved === 'dark' ? 'dark' : 'light';
  });

  const [lang, setLang] = useState<UiLang>(() => {
    const saved = localStorage.getItem('refcheck_lang');
    return saved === 'en' ? 'en' : 'zh';
  });

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
    localStorage.setItem('refcheck_theme', theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem('refcheck_lang', lang);
  }, [lang]);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  }, []);

  const toggleLang = useCallback(() => {
    setLang((prev) => (prev === 'zh' ? 'en' : 'zh'));
  }, []);

  return { theme, lang, setTheme, setLang, toggleTheme, toggleLang } as const;
}
