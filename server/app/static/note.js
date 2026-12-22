// Opens notes that need a password or can be read only once.
const gate = document.getElementById("gate");
const password = document.getElementById("password");
const button = gate.querySelector("button");
const error = document.getElementById("error");
let opened;

function decrypt(cipher, secret) {
  const { sodium } = window;
  const key = sodium.crypto_pwhash(
    sodium.crypto_aead_xchacha20poly1305_ietf_KEYBYTES,
    secret,
    sodium.from_base64(cipher.salt),
    3,
    8 * 1024 * 1024,
    sodium.crypto_pwhash_ALG_ARGON2I13
  );
  return sodium.crypto_aead_xchacha20poly1305_ietf_decrypt(
    null,
    sodium.from_base64(cipher.cipher),
    null,
    sodium.from_base64(cipher.iv),
    key,
    "text"
  );
}

gate.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  error.textContent = "";
  try {
    if (!opened) {
      const response = await fetch(`/monographs/${gate.dataset.id}/view`);
      if (!response.ok) throw new Error("This note is no longer available.");
      opened = await response.json();
    }
    let html = opened.html;
    if (opened.encrypted) {
      await window.sodium.ready;
      let text;
      try {
        text = decrypt(opened.encrypted, password.value);
      } catch {
        throw new Error("The password is not correct.");
      }
      html = window.DOMPurify.sanitize(JSON.parse(text).data, { FORBID_TAGS: ["style", "form", "input"] });
    }
    document.getElementById("note").innerHTML = html;
    gate.hidden = true;
  } catch (e) {
    error.textContent = e.message;
  }
  button.disabled = false;
});
