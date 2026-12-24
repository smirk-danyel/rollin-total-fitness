/*!
 * Start Bootstrap - Shop Homepage v5.0.6 (https://startbootstrap.com/template/shop-homepage)
 * Copyright 2013-2023 Start Bootstrap
 * Licensed under MIT (https://github.com/StartBootstrap/startbootstrap-shop-homepage/blob/master/LICENSE)
 */
// This file is intentionally blank
// Use this file to add JavaScript to your project

// HOMEPAGE PRODUCTS - SEQUENTIAL SCROLL REVEAL
(() => {
  const canReveal =
    !window.matchMedia("(prefers-reduced-motion: reduce)").matches &&
    "IntersectionObserver" in window;

  if (canReveal) {
    document.documentElement.classList.add("has-scroll-reveal");
  }

  document.addEventListener("DOMContentLoaded", function () {
    const productsSection = document.querySelector(".home-products");

    if (!productsSection || !canReveal) return;

    const productCards = Array.from(
      productsSection.querySelectorAll(".product-col"),
    );

    let animationStarted = false;

    const revealProducts = () => {
      if (animationStarted) return;

      animationStarted = true;

      // Reveal the heading first.
      productsSection.classList.add("is-visible");

      // Then reveal cards one by one.
      productCards.forEach((card, index) => {
        const delay = 1400 + index * 450;

        window.setTimeout(() => {
          card.classList.add("is-visible");
        }, delay);
      });
    };

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            revealProducts();
            observer.unobserve(entry.target);
          }
        });
      },
      {
        threshold: 0.05,
        rootMargin: "0px",
      },
    );

    observer.observe(productsSection);
  });
})();

// HOMEPAGE CATEGORY CONTINUOUS MARQUEE
document.addEventListener("DOMContentLoaded", function () {
  const marquee = document.querySelector(".home-category-marquee");

  if (!marquee) return;

  const track = marquee.querySelector(".home-category-grid");

  if (!track || track.dataset.marqueeInitialized === "true") return;

  const cards = Array.from(track.children);

  if (!cards.length || cards[0].classList.contains("home-category-empty")) {
    return;
  }

  // Move the original category cards into the first group.
  const firstGroup = document.createElement("div");
  firstGroup.className = "home-category-group";

  firstGroup.append(...cards);

  // Create an identical second group for seamless looping.
  const secondGroup = firstGroup.cloneNode(true);
  secondGroup.setAttribute("aria-hidden", "true");

  // Keep duplicate links out of keyboard navigation.
  secondGroup.querySelectorAll("a").forEach((link) => {
    link.setAttribute("tabindex", "-1");
  });

  track.replaceChildren(firstGroup, secondGroup);
  track.dataset.marqueeInitialized = "true";
});

// NAVBAR - COMPACT ON SCROLL
document.addEventListener("DOMContentLoaded", function () {
  const navbar = document.querySelector(".site-navbar");

  if (!navbar) return;

  const handleNavbarScroll = () => {
    navbar.classList.toggle("is-scrolled", window.scrollY > 40);
  };

  // Set the correct state when the page loads.
  handleNavbarScroll();

  // Update navbar state while scrolling.
  window.addEventListener("scroll", handleNavbarScroll, {
    passive: true,
  });
});
