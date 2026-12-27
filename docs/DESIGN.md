# Görsel tasarım ve test

Phrasal Verb Rehberi, [ortak tasarım standardını](https://github.com/cisey/cisey/blob/main/DESIGN_SYSTEM.md) sıcak nötr zeminler, sistem fontu, 12 px kartlar, 10 px kontroller, 44 px dokunma hedefleri ve görünür klavye odağı ile uygular. Terracotta vurgu korunur. Düzen ekran genişliğine uyarlanır; ayrı görünüm seçimi yoktur.

Site, Hugo/PaperMod tarafından üretilmiş HTML çıktısını içerir. Kaynak şablonlar bu depoda bulunmadığından tüm HTML belgelerine aynı yerel tema betiği etiketi bir defa eklenir. Yeniden üretimde bu etiket korunmalıdır: `<script defer src="/phrasalverbs/assets/js/theme.js"></script>`. Betik eski `pref-theme` tercih anahtarını korur; tercih yoksa sistem temasını izler ve depolama kapalı olsa da sekme içinde çalışır. Sözlük verileri, bağlantılar ve oyun davranışı değiştirilmez.

Yerel tarayıcı regresyonu: Python + Playwright kurulu ortamda `python -B tests/design_smoke.py` çalıştırın. İsteğe bağlı mevcut ekran görüntüsü dizinini ilk parametre olarak verin. Test 320, 390, 1366 px genişliklerde iki temayı, aramayı, kategorileri, A–Z dizinini, detayları ve oyunu çalıştırır. Harici ağ engellenir; mevcut Fuse araması yerel kayıtlı kütüphaneyle, konuşma düğmesi sahte SpeechSynthesis ile test edilir. Gerçek ses kalitesi veya canlı analitik/reklam servisi bu test kapsamında değildir.
