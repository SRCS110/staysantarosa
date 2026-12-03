/* Stay Santa Rosa: small dismissible promo, top right of the home hero. */
(function () {
  var el = document.getElementById('heroPromo');
  if (!el) return;
  var KEY = 'ssr-promo-hotdate-closed';
  try { if (sessionStorage.getItem(KEY)) return; } catch (e) {}
  var hide = el.getAttribute('data-hide-after');
  if (hide) {
    var d = new Date(), t = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
    if (t > hide) return;
  }
  el.hidden = false;
  setTimeout(function () { el.classList.add('is-in'); }, 900);
  el.querySelector('.hero-promo-close').addEventListener('click', function () {
    el.classList.remove('is-in');
    setTimeout(function () { el.hidden = true; }, 350);
    try { sessionStorage.setItem(KEY, '1'); } catch (e) {}
  });
})();
