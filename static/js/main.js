document.addEventListener('DOMContentLoaded', function () {
  var toggle = document.getElementById('menu-toggle');
  var menu = document.getElementById('mobile-menu');
  if (toggle && menu) {
    toggle.addEventListener('click', function () {
      menu.classList.toggle('hidden');
    });
  }

  var dateEl = document.getElementById('live-date');
  var timeEl = document.getElementById('live-time');
  if (dateEl && timeEl) {
    var pad = function (n) { return String(n).padStart(2, '0'); };

    var updateClock = function () {
      var now = new Date();
      var hours = now.getHours();
      var ampm = hours >= 12 ? 'PM' : 'AM';
      hours = hours % 12 || 12;

      dateEl.textContent = now.toLocaleDateString(undefined, {
        weekday: 'short', month: 'short', day: 'numeric'
      });
      timeEl.textContent = pad(hours) + ':' + pad(now.getMinutes()) + ':' + pad(now.getSeconds()) + ' ' + ampm;
    };

    updateClock();
    setInterval(updateClock, 1000);
  }
});
