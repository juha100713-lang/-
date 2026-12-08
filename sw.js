const CACHE_NAME = 'baseball-central-v1.0';

// 캐싱할 기본 정적 파일 목록
const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/manifest.json'
];

// 1. 서비스 워커 설치 (Install): 정적 자원 사전 캐싱
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      console.log('[Service Worker] Caching App Shell & Static Assets');
      return cache.addAll(STATIC_ASSETS);
    })
  );
  self.skipWaiting(); // 이전 서비스 워커 즉시 대기 해제
});

// 2. 서비스 워커 활성화 (Activate): 구버전 캐시 자동 정리
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cache) => {
          if (cache !== CACHE_NAME) {
            console.log('[Service Worker] Deleting Old Cache:', cache);
            return caches.delete(cache);
          }
        })
      );
    })
  );
  self.clients.claim(); // 모든 클라이언트 즉시 제어
});

// 3. 네트워크 요청 가로채기 (Fetch)
self.addEventListener('fetch', (event) => {
  const reqUrl = new URL(event.request.url);

  // 💡 API 데이터 요청 (/api/*): Network-First 전략
  // 네트워크에서 최신 데이터를 먼저 가져오고, 인터넷 연결이 끊겼을 때만 캐시된 데이터 반환
  if (reqUrl.pathname.startsWith('/api/')) {
    event.respondWith(
      fetch(event.request)
        .then((networkResponse) => {
          // 정상 응답 수신 시 캐시 갱신
          if (networkResponse && networkResponse.status === 200) {
            const responseToCache = networkResponse.clone();
            caches.open(CACHE_NAME).then((cache) => {
              cache.put(event.request, responseToCache);
            });
          }
          return networkResponse;
        })
        .catch(() => {
          // 네트워크 실패(오프라인) 시 캐시된 API 응답 제공
          console.log('[Service Worker] Serving Offline API Cache for:', reqUrl.pathname);
          return caches.match(event.request);
        })
    );
  } 
  // 💡 정적 자원 (HTML, CSS, JS, 이미지): Cache-First 전략
  // 캐시를 먼저 확인하고 없으면 네트워크에서 가져와 저장
  else {
    event.respondWith(
      caches.match(event.request).then((cachedResponse) => {
        if (cachedResponse) {
          return cachedResponse;
        }
        return fetch(event.request).then((networkResponse) => {
          if (!networkResponse || networkResponse.status !== 200 || networkResponse.type !== 'basic') {
            return networkResponse;
          }
          const responseToCache = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => {
            cache.put(event.request, responseToCache);
          });
          return networkResponse;
        });
      })
    );
  }
});