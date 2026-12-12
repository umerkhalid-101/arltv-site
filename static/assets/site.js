document.addEventListener("DOMContentLoaded",function(){
var b=document.querySelector(".menu"),d=document.querySelector(".drawer");
if(b&&d)b.addEventListener("click",function(){var o=d.classList.toggle("open");b.setAttribute("aria-expanded",o)});
});
(function () {
  var el = document.getElementById('clk');
  if (!el) return;
  function tick() {
    try {
      el.textContent = new Date().toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Karachi'});
    } catch (e) {}
  }
  tick(); setInterval(tick, 15000);
})();

/* Sound button for players whose controls are hidden */
(function () {
  var frames = document.querySelectorAll('.player iframe[src*="youtube"], .mt-p iframe[src*="youtube"]');
  frames.forEach(function (f) {
    var box = f.parentNode;
    box.style.position = 'relative';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'snd';
    btn.setAttribute('aria-label', 'آواز آن کریں');
    btn.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M3 9v6h4l5 5V4L7 9H3z"/><path class="w" d="M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><span>آواز</span>';
    var muted = true;
    function cmd(func, args) {
      f.contentWindow && f.contentWindow.postMessage(JSON.stringify({event: 'command', func: func, args: args || []}), '*');
    }
    btn.addEventListener('click', function () {
      muted = !muted;
      if (muted) { cmd('mute'); } else { cmd('unMute'); cmd('setVolume', [100]); cmd('playVideo'); }
      btn.classList.toggle('on', !muted);
      btn.querySelector('span').textContent = muted ? 'آواز' : 'بند کریں';
    });
    box.appendChild(btn);
  });
})();
