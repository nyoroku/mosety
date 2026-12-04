document.querySelectorAll(".tour-gallery").forEach(gallery => {
  const track = gallery.querySelector(".tour-gallery-track");
  const step = direction => track.scrollBy({left: direction * track.clientWidth});
  track.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      step(event.key === "ArrowLeft" ? -1 : 1);
    }
  });
  gallery.querySelectorAll("[data-gallery-step]").forEach(button => {
    button.hidden = false;
    button.addEventListener("click", () => step(Number(button.dataset.galleryStep)));
  });
});
