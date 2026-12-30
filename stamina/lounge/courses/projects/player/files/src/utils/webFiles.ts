/**
 * Свои фото и музыка в браузере. Адрес blob: живёт до перезагрузки страницы, поэтому сам файл
 * лежит в IndexedDB, в данных хранится «webfile://<id>», а для показа берётся свежий blob:.
 */
import { Platform } from "react-native";

const PREFIX = "webfile://";
const urls = new Map<string, string>();

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open("lobstars-files", 1);
    req.onupgradeneeded = () => req.result.createObjectStore("files");
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function loadWebFiles(): Promise<void> {
  if (Platform.OS !== "web" || typeof indexedDB === "undefined") return;
  try {
    const db = await open();
    await new Promise<void>((resolve, reject) => {
      const req = db.transaction("files").objectStore("files").openCursor();
      req.onsuccess = () => {
        const cur = req.result;
        if (!cur) return resolve();
        urls.set(PREFIX + String(cur.key), URL.createObjectURL(cur.value as Blob));
        cur.continue();
      };
      req.onerror = () => reject(req.error);
    });
    db.close();
  } catch {
    // приватный режим: файлы проживут до закрытия окна
  }
}

/** Сохраняет выбранный файл и возвращает постоянный адрес; не вышло — исходный. */
export async function keepWebFile(uri: string, id: string): Promise<string> {
  if (Platform.OS !== "web" || !/^(blob|data):/i.test(uri)) return uri;
  try {
    const blob = await (await fetch(uri)).blob();
    const db = await open();
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction("files", "readwrite");
      tx.objectStore("files").put(blob, id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
    db.close();
    urls.set(PREFIX + id, URL.createObjectURL(blob));
    return PREFIX + id;
  } catch {
    return uri;
  }
}

export const isWebFile = (url: string): boolean => url.startsWith(PREFIX);
export const webFileUrl = (url: string): string | null => urls.get(url) ?? null;
