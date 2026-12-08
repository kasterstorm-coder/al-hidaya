self.addEventListener('push', function(event) {
    const data = event.data ? event.data.json() : {};
    const title = data.title || 'Al-Hidaya';
    const options = {
        body: data.body || 'Время намаза',
        icon: '/static/icon.png',
        badge: '/static/icon.png'
    };
    event.waitUntil(self.registration.showNotification(title, options));
});