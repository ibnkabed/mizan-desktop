/* The app hands over the saved budget and its settings first, then the page starts. Without the app (a browser, in the
   page's tests) it starts at once. */
(function () {
    'use strict';
    const start = shell => {
        window.MIZAN = shell || {};
        if (window.MIZAN.locked) {
            document.querySelector('.page').innerHTML = '<div class="locked"><p>Your budget is there, but another program is holding its file. Close Mizan, then open it again.</p><p dir="rtl">ميزانيتك موجودة، لكن برنامجًا آخر يمسك ملفها. أغلق ميزان ثم افتحه من جديد.</p><small></small></div>';
            document.querySelector('.locked small').textContent = window.MIZAN.locked;
            return;
        }
        const script = document.createElement('script');
        script.src = 'app.js';
        document.body.append(script);
    };
    if (location.hash === '#browser') { start({}); return; }
    const ask = () => window.pywebview.api.begin().then(start);
    if (window.pywebview && window.pywebview.api && window.pywebview.api.begin) ask();
    else addEventListener('pywebviewready', ask, { once: true });
    addEventListener('contextmenu', e => e.preventDefault());
})();
