"use strict";

const status = document.querySelector("#status");
const signIn = document.querySelector("#sign-in");
const signOut = document.querySelector("#sign-out");
const cart = document.querySelector("#cart");
const products = document.querySelector("#products");
const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const images = {
  keyboard: "images/teclado-mecanico.jpg",
  chair: "images/cadeira-gamer.jpg",
  headset: "images/headset.jpg"
};
let config;
let session;
let busy = false;

function base64url(bytes) {
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function login() {
  const verifier = base64url(crypto.getRandomValues(new Uint8Array(32)));
  const state = base64url(crypto.getRandomValues(new Uint8Array(24)));
  const challenge = base64url(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier))));
  sessionStorage.setItem("cart-oauth", JSON.stringify({ verifier, state }));
  const params = new URLSearchParams({
    client_id: config.clientId, response_type: "code", scope: "openid",
    redirect_uri: config.siteUrl, state, code_challenge: challenge, code_challenge_method: "S256"
  });
  location.assign(config.authUrl + "/oauth2/authorize?" + params);
}

async function finishLogin(params) {
  const pending = JSON.parse(sessionStorage.getItem("cart-oauth") || "null");
  sessionStorage.removeItem("cart-oauth");
  history.replaceState({}, "", location.pathname);
  if (!pending || pending.state !== params.get("state") || !params.has("code")) {
    throw new Error("Sign-in could not be verified. Please try again.");
  }
  const response = await fetch(config.authUrl + "/oauth2/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code", client_id: config.clientId,
      redirect_uri: config.siteUrl, code: params.get("code"), code_verifier: pending.verifier
    })
  });
  if (!response.ok) throw new Error("Sign-in failed. Please try again.");
  const token = await response.json();
  session = { accessToken: token.access_token, expiresAt: Date.now() + token.expires_in * 1000 };
  sessionStorage.setItem("cart-session", JSON.stringify(session));
}

function clearSession(message) {
  sessionStorage.removeItem("cart-session");
  session = null;
  products.replaceChildren();
  cart.hidden = true;
  signOut.hidden = true;
  signIn.hidden = false;
  status.textContent = message;
}

async function api(path, method = "GET", body) {
  if (!session || Date.now() >= session.expiresAt) {
    clearSession("Your session has expired. Sign in again.");
    return null;
  }
  const headers = { Authorization: "Bearer " + session.accessToken };
  if (body) headers["content-type"] = "application/json";
  const response = await fetch(config.apiUrl + path, {
    method, headers, body: body ? JSON.stringify(body) : undefined
  });
  if (response.status === 401 || response.status === 403) {
    clearSession("Sign in again to access your cart.");
    return null;
  }
  if (!response.ok) throw new Error("Request failed (" + response.status + "). Please retry.");
  return response.json();
}

function money(cents) {
  return currency.format(cents / 100);
}

function control(label, action, cssClass = "") {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.className = cssClass;
  button.addEventListener("click", action);
  return button;
}

function render(snapshot) {
  products.replaceChildren();
  for (const product of snapshot.catalog) {
    const quantity = snapshot.items.find(item => item.productId === product.productId)?.quantity || 0;
    const card = document.createElement("article");
    card.className = "product";
    const image = document.createElement("img");
    image.src = images[product.productId];
    image.alt = "";
    const details = document.createElement("div");
    const heading = document.createElement("h3");
    heading.textContent = product.name;
    const price = document.createElement("p");
    price.textContent = money(product.priceCents);
    details.append(heading, price);
    const actions = document.createElement("div");
    actions.className = "controls";
    const decrease = control("−", () => change(product.productId, quantity - 1));
    decrease.setAttribute("aria-label", "Decrease " + product.name);
    decrease.disabled = quantity === 0;
    const amount = document.createElement("span");
    amount.className = "quantity";
    amount.textContent = quantity;
    const increase = control("+", () => change(product.productId, quantity + 1));
    increase.setAttribute("aria-label", "Increase " + product.name);
    increase.disabled = quantity === 99;
    const remove = control("Remove", () => change(product.productId, 0), "remove");
    remove.setAttribute("aria-label", "Remove " + product.name);
    remove.disabled = quantity === 0;
    actions.append(decrease, amount, increase, remove);
    card.append(image, details, actions);
    products.append(card);
  }
  document.querySelector("#item-count").textContent = snapshot.items.reduce((sum, item) => sum + item.quantity, 0);
  document.querySelector("#total").textContent = money(snapshot.totalCents);
  cart.hidden = false;
  status.textContent = "Your cart is saved in AWS.";
}

async function change(productId, quantity) {
  if (busy) return;
  busy = true;
  products.querySelectorAll("button").forEach(button => button.disabled = true);
  status.textContent = "Saving…";
  try {
    const path = "/cart/" + encodeURIComponent(productId);
    const snapshot = quantity === 0 ? await api(path, "DELETE") : await api(path, "PUT", { quantity });
    if (snapshot) render(snapshot);
  } catch (error) {
    // Recover the current server state if a response was lost after a write.
    const message = error.message;
    try {
      const snapshot = await api("/cart");
      if (snapshot) render(snapshot);
    } catch {
      products.replaceChildren();
      cart.hidden = true;
    }
    status.textContent = message + " Reload the page to refresh your cart.";
  } finally {
    busy = false;
  }
}

async function initialize() {
  try {
    const response = await fetch("config.json", { cache: "no-store" });
    if (!response.ok) throw new Error("The lab configuration is missing.");
    config = await response.json();
    const params = new URLSearchParams(location.search);
    if (params.has("code") || params.has("error")) await finishLogin(params);
    else session = JSON.parse(sessionStorage.getItem("cart-session") || "null");
    if (!session || Date.now() >= session.expiresAt) {
      clearSession("Sign in to view and update your personal cart.");
      return;
    }
    signOut.hidden = false;
    const snapshot = await api("/cart");
    if (snapshot) render(snapshot);
  } catch (error) {
    if (config) clearSession(error.message);
    else status.textContent = error.message;
  }
}

signIn.addEventListener("click", () => login().catch(error => status.textContent = error.message));
signOut.addEventListener("click", () => {
  clearSession("Signed out.");
  location.assign(config.authUrl + "/logout?" + new URLSearchParams({
    client_id: config.clientId, logout_uri: config.siteUrl
  }));
});
initialize();
