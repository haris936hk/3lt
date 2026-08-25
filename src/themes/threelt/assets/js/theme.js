(function () {
  "use strict";

  function initMobileMenu() {
    var menu = document.querySelector("[data-mobile-menu]");
    var openButton = document.querySelector("[data-menu-open]");
    var closeButton = document.querySelector("[data-menu-close]");

    if (!menu || !openButton || !closeButton) {
      return;
    }

    var previouslyFocused = null;

    function openMenu() {
      previouslyFocused = document.activeElement;
      menu.hidden = false;
      openButton.setAttribute("aria-expanded", "true");
      document.body.classList.add("threelt-menu-is-open");
      closeButton.focus();
    }

    function closeMenu(restoreFocus) {
      menu.hidden = true;
      openButton.setAttribute("aria-expanded", "false");
      document.body.classList.remove("threelt-menu-is-open");
      if (restoreFocus && previouslyFocused) {
        previouslyFocused.focus();
      }
    }

    openButton.addEventListener("click", openMenu);
    closeButton.addEventListener("click", function () {
      closeMenu(true);
    });

    menu.querySelectorAll("[data-menu-link]").forEach(function (link) {
      link.addEventListener("click", function () {
        closeMenu(false);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !menu.hidden) {
        closeMenu(true);
      }
    });
  }

  function initMissionDisclosure() {
    var toggle = document.querySelector("[data-mission-toggle]");
    var copy = document.querySelector("[data-mission-copy]");

    if (!toggle || !copy) {
      return;
    }

    toggle.addEventListener("click", function () {
      var expanded = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", String(!expanded));
      copy.classList.toggle("is-expanded", !expanded);
      toggle.textContent = expanded
        ? toggle.getAttribute("data-more-label")
        : toggle.getAttribute("data-less-label");
    });
  }

  function initIssueJumpList() {
    var toggle = document.querySelector("[data-issue-jump-toggle]");
    var panel = document.querySelector("[data-issue-jump-panel]");
    var indicator = document.querySelector("[data-issue-jump-indicator]");
    if (!toggle || !panel) return;

    function setExpanded(expanded) {
      toggle.setAttribute("aria-expanded", String(expanded));
      panel.classList.toggle("is-open", expanded);
      if (indicator) indicator.textContent = expanded ? "\u2212" : "+";
    }
    toggle.addEventListener("click", function () {
      setExpanded(toggle.getAttribute("aria-expanded") !== "true");
    });
    panel.querySelectorAll("[data-issue-jump-link]").forEach(function (link) {
      link.addEventListener("click", function () { setExpanded(false); });
    });
  }

  function initSearchFilters() {
    var toggle = document.querySelector("[data-search-filters-toggle]");
    var filters = document.querySelector("[data-search-filters]");
    var indicator = document.querySelector("[data-search-filters-indicator]");
    if (!toggle || !filters) return;
    toggle.addEventListener("click", function () {
      var expanded = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", String(expanded));
      filters.classList.toggle("is-open", expanded);
      if (indicator) indicator.textContent = expanded ? "\u2212" : "+";
    });
  }

  function initContactForm() {
    var form = document.querySelector("[data-contact-form]");
    if (!form) return;
    var sender = form.querySelector('[name="sender"]');
    var subject = form.querySelector('[name="subject"]');
    var body = form.querySelector('[name="body"]');
    if (sender) sender.setAttribute("placeholder", "you@institution.edu");
    if (subject) subject.setAttribute("placeholder", "Brief subject of your enquiry");
    if (body) body.setAttribute("placeholder", "Write your message here");
  }

  function initAnalyticsConsent() {
    var banner = document.querySelector("[data-analytics-consent]");
    var manageButtons = document.querySelectorAll("[data-analytics-manage]");
    if (!banner) return;

    var storageKey = "threelt-analytics-consent";
    var analyticsLoaded = false;

    function loadAnalytics() {
      if (analyticsLoaded) return;
      analyticsLoaded = true;

      var analyticsId = banner.getAttribute("data-analytics-id");
      var analyticsVersion = banner.getAttribute("data-analytics-version");
      if (!analyticsId) return;

      if (analyticsVersion === "4") {
        var script = document.createElement("script");
        script.async = true;
        script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(analyticsId);
        document.head.appendChild(script);
        window.dataLayer = window.dataLayer || [];
        window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
        window.gtag("js", new Date());
        window.gtag("config", analyticsId, { anonymize_ip: true });
      } else {
        window.GoogleAnalyticsObject = "ga";
        window.ga = window.ga || function () { (window.ga.q = window.ga.q || []).push(arguments); };
        window.ga.l = Number(new Date());
        var legacyScript = document.createElement("script");
        legacyScript.async = true;
        legacyScript.src = "https://www.google-analytics.com/analytics.js";
        document.head.appendChild(legacyScript);
        window.ga("create", analyticsId, "auto");
        window.ga("set", "anonymizeIp", true);
        window.ga("send", "pageview");
      }
    }

    function saveChoice(choice) {
      try { window.localStorage.setItem(storageKey, choice); } catch (error) { /* Storage may be unavailable. */ }
      banner.hidden = true;
      if (choice === "accepted") loadAnalytics();
    }

    function readChoice() {
      try { return window.localStorage.getItem(storageKey); } catch (error) { return null; }
    }

    banner.querySelector("[data-analytics-accept]").addEventListener("click", function () { saveChoice("accepted"); });
    banner.querySelector("[data-analytics-reject]").addEventListener("click", function () { saveChoice("rejected"); });
    manageButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        banner.hidden = false;
        banner.querySelector("[data-analytics-accept]").focus();
      });
    });

    var choice = readChoice();
    if (choice === "accepted") loadAnalytics();
    else if (choice !== "rejected") banner.hidden = false;
  }

  document.addEventListener("DOMContentLoaded", function () {
    initMobileMenu();
    initMissionDisclosure();
    initIssueJumpList();
    initSearchFilters();
    initContactForm();
    initAnalyticsConsent();
  });
})();
