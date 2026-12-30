// SPDX-License-Identifier: AGPL-3.0-only
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

export interface Edition {
  date: string;
  date_label: string;
  title: string;
  story: string;
  weather: { text: string; source: string };
  styles: string[];
  news_date?: string;
  news: { headline: string; summary: string; event_date: string; sources: string[] }[];
  manifest: { edition_id?: string; date: string; preview: string; image: string; sha256: string };
}

export const archive: Edition[] = JSON.parse(readFileSync(resolve(process.cwd(), '.public/archive.json'), 'utf8'));
// Preserve the Python publisher's canonical ordering, including legacy editions.
export const days = new Map<string, Edition[]>();
export const months = new Map<string, string[]>();
for (const edition of archive) {
  if (!days.has(edition.date)) {
    days.set(edition.date, []);
    const month = edition.date.slice(0, 7);
    if (!months.has(month)) months.set(month, []);
    months.get(month)!.push(edition.date);
  }
  days.get(edition.date)!.push(edition);
}

export const editionId = (e: Edition) => e.manifest.edition_id ?? e.manifest.preview.split('/')[1];
export const url = (path: string) => import.meta.env.BASE_URL.replace(/\/$/, '') + '/' + path;
export const editionUrl = (e: Edition, file = 'index.html') => url('editions/' + editionId(e) + '/' + file);
export const dayUrl = (day: string) => url('days/' + day + '/index.html');
export const imageCount = (n: number) => n + (n === 1 ? ' bild' : ' bilder');

export function editionTime(e: Edition) {
  const m = editionId(e).match(/--(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(\d{6})Z$/);
  if (!m) return null;
  const [,y,mo,d,h,min,s,us] = m;
  const iso = y+'-'+mo+'-'+d+'T'+h+':'+min+':'+s+'.'+us.slice(0,3)+'Z';
  const instant = new Date(iso);
  return { iso, label: 'kl. ' + new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Europe/Stockholm', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).format(instant) };
}
export function monthTitle(month: string) {
  const names = ['Januari','Februari','Mars','April','Maj','Juni','Juli','Augusti','September','Oktober','November','December'];
  return names[Number(month.slice(5,7))-1] + ' ' + month.slice(0,4);
}
