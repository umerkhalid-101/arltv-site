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
