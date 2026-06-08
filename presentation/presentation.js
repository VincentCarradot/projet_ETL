const slides = [...document.querySelectorAll(".slide")];
const currentSlide = document.getElementById("currentSlide");
const totalSlides = document.getElementById("totalSlides");
const progressBar = document.getElementById("progressBar");
const previousButton = document.getElementById("previousButton");
const nextButton = document.getElementById("nextButton");
const fullscreenButton = document.getElementById("fullscreenButton");

let index = Math.max(0, slides.findIndex((slide) => `#${slide.id}` === window.location.hash));

totalSlides.textContent = String(slides.length).padStart(2, "0");

function showSlide(nextIndex, updateHistory = true) {
  index = Math.max(0, Math.min(nextIndex, slides.length - 1));

  slides.forEach((slide, slideIndex) => {
    slide.classList.toggle("active", slideIndex === index);
    slide.setAttribute("aria-hidden", slideIndex !== index);
  });

  currentSlide.textContent = String(index + 1).padStart(2, "0");
  progressBar.style.width = `${((index + 1) / slides.length) * 100}%`;
  document.title = `${slides[index].dataset.title} · CineMerge`;

  if (updateHistory) {
    history.replaceState(null, "", `#${slides[index].id}`);
  }
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen?.();
  } else {
    document.exitFullscreen?.();
  }
}

previousButton.addEventListener("click", () => showSlide(index - 1));
nextButton.addEventListener("click", () => showSlide(index + 1));
fullscreenButton.addEventListener("click", toggleFullscreen);

document.addEventListener("keydown", (event) => {
  if (["ArrowRight", "PageDown", " "].includes(event.key)) {
    event.preventDefault();
    showSlide(index + 1);
  }
  if (["ArrowLeft", "PageUp"].includes(event.key)) {
    event.preventDefault();
    showSlide(index - 1);
  }
  if (event.key === "Home") showSlide(0);
  if (event.key === "End") showSlide(slides.length - 1);
  if (event.key.toLowerCase() === "f") toggleFullscreen();
  if (event.key.toLowerCase() === "n") document.body.classList.toggle("notes-visible");
});

let touchStart = null;
document.addEventListener("touchstart", (event) => {
  touchStart = event.changedTouches[0].clientX;
}, { passive: true });
document.addEventListener("touchend", (event) => {
  if (touchStart === null) return;
  const delta = event.changedTouches[0].clientX - touchStart;
  if (Math.abs(delta) > 60) showSlide(index + (delta < 0 ? 1 : -1));
  touchStart = null;
}, { passive: true });

window.addEventListener("hashchange", () => {
  const hashIndex = slides.findIndex((slide) => `#${slide.id}` === window.location.hash);
  if (hashIndex >= 0) showSlide(hashIndex, false);
});

showSlide(index, false);
