import { useState, useEffect } from 'react';

const CACHE_NAME = 'kiosk-images-v1';
const MAX_PARALLEL = 4;

const memory = new Map();
const inflight = new Map();
const waiting = [];
let active = 0;

const hasCacheStorage = () => typeof caches !== 'undefined';

const limited = (task) =>
  new Promise((resolve, reject) => {
    const start = () => {
      active += 1;
      task()
        .then(resolve, reject)
        .finally(() => {
          active -= 1;
          const next = waiting.shift();
          if (next) next();
        });
    };
    if (active < MAX_PARALLEL) start();
    else waiting.push(start);
  });

const openCache = () => (hasCacheStorage() ? caches.open(CACHE_NAME).catch(() => null) : Promise.resolve(null));

export const hasImageInMemory = (src) => memory.has(src);

export const loadImage = (src) => {
  if (memory.has(src)) return Promise.resolve(memory.get(src));
  if (inflight.has(src)) return inflight.get(src);

  const promise = (async () => {
    const cache = await openCache();
    let blob;
    const hit = cache ? await cache.match(src).catch(() => null) : null;
    if (hit) {
      blob = await hit.blob();
    } else {
      const res = await limited(() => fetch(src));
      if (!res.ok) throw new Error(`Image request failed: ${res.status}`);
      if (cache && !res.redirected) cache.put(src, res.clone()).catch(() => {});
      blob = await res.blob();
    }
    const objectUrl = URL.createObjectURL(blob);
    memory.set(src, objectUrl);
    return objectUrl;
  })().finally(() => inflight.delete(src));

  inflight.set(src, promise);
  return promise;
};

export const pruneImageCache = async (validUrls) => {
  const cache = await openCache();
  if (!cache) return;
  const keep = new Set(validUrls);
  const keys = await cache.keys();
  await Promise.all(keys.filter((req) => !keep.has(req.url)).map((req) => cache.delete(req)));
};

export const useCachedImage = (src) => {
  const [url, setUrl] = useState(() => (src && memory.get(src)) || null);

  useEffect(() => {
    if (!src) {
      setUrl(null);
      return undefined;
    }
    if (memory.has(src)) {
      setUrl(memory.get(src));
      return undefined;
    }
    let alive = true;
    loadImage(src)
      .then((u) => alive && setUrl(u))
      .catch(() => alive && setUrl(src));
    return () => {
      alive = false;
    };
  }, [src]);

  return url;
};
