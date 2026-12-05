// Nonaktifkan tombol setelah formulir dikirim agar tidak terkirim dua kali.
// Formulir tetap dapat digunakan tanpa JavaScript karena diproses oleh Flask.
document.querySelectorAll('form').forEach(form => {
  form.addEventListener('submit', () => {
    const button = form.querySelector(
      'button[type="submit"], button:not([type])'
    );
    if (button) {
      button.disabled = true;
      button.textContent = 'Tunggu sebentar...';
    }
  });
});
// Muat ulang halaman dari cache navigasi agar tombol kirim dapat digunakan kembali.
window.addEventListener('pageshow', event => {
  if (event.persisted) {
    window.location.reload();
  }
});
