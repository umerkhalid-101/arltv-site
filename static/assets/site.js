document.addEventListener("DOMContentLoaded",function(){
var b=document.querySelector(".menu"),d=document.querySelector(".drawer");
if(b&&d)b.addEventListener("click",function(){var o=d.classList.toggle("open");b.setAttribute("aria-expanded",o)});
});