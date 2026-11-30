document.querySelectorAll(".tour-gallery").forEach(gallery => {
  const track = gallery.querySelector(".tour-gallery-track");
  gallery.querySelectorAll("[data-gallery-step]").forEach(button => {
    button.hidden = false;
    button.addEventListener("click", () => track.scrollBy({left: Number(button.dataset.galleryStep) * track.clientWidth}));
  });
});
