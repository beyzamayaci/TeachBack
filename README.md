# TeachBack

- **Takım Numarası:** Group 9
- **Takım Üyeleri:** Beyza Mayacı, Şevval Ahıshalı, Irmak Uygun
- **Canlı Uygulama URL:** https://group9.gdgoncampusyu.com
- **Sunum / Slayt Linki (varsa):** ...

## Test / Demo Hesabı

Uygulamada giriş ekranı vardır. Kayıt ol sayfasından (`/signup`) kendi hesabını oluşturabilirsiniz. İlk kayıttan sonra açılan "öğrenme geçmişi" penceresi isteğe bağlıdır ("Şimdilik atla" ile geçilebilir).

- **Kullanıcı adı / E-posta:** demo@teachback.dev
- **Şifre:** Demo12345!

Bu hesap demo verisiyle birlikte gelir (günlük analiz, öğrenme yolu ve topluluk sayfaları dolu görünür). Sunucuda demo verisi yoksa `docker compose exec backend python -m app.seed` komutuyla yüklenir.

Takımın kendi mock veri seti (5 öğrenci, 6 ders, 12 PDF; ör. deniz@example.com / Demo12345!) için: `docker compose exec backend python -m app.seed_dataset` (ya da `.env` içinde `SEED_MOCK_DATASET=1`). `ANTHROPIC_API_KEY` tanımlıysa kavramları çıkarır ve veri setindeki anlatımları TeachBack oturumu olarak gönderip yapay zekânın sonucunu `expected_status` ile karşılaştırır.

## Problem ve Çözüm

Öğrenciler bir konuyu "anladıklarını" sanır, ama kendi cümleleriyle anlatmaya çalışınca nelerin eksik ya da karışık olduğunu fark eder. TeachBack, öğrencinin yüklediği ders materyallerini okur, öğrenciden bir kavramı kendi sözleriyle anlatmasını ister ve anlatımı materyallere göre değerlendirir. Çıktı olarak öğrencinin kendi cümlelerinden alıntılarla desteklenmiş bir geri bildirim (doğru, kısmen doğru, yanlış, emin olunamayan), sıradaki adımları gösteren bir öğrenme yolu, günlük analiz ve aynı okuldaki öğrencilerin zorlandığı terimleri gösteren topluluk görünümü sunar. Bahsedilmeyen bir kavram "yanlış" sayılmaz, "henüz kontrol edilmedi" olarak kalır.

## Agentic Mimari

Agent tek bir prompt ile metin döndürmez. Her görev için ayrı, yapısı zorlanmış (forced tool use) bir model çağrısı yapılır; sonuçlar sunucu kurallarıyla doğrulanır ve ancak ondan sonra kullanıcıya gösterilir.

- **Kullanılan LLM Sağlayıcı / Model:** Anthropic Claude, `claude-haiku-5-5` (bir adaptör arkasında; model `LLM_MODEL` ile değiştirilir).
- **Agent Araçları (Tools):**
  - `extract_concepts`: Yüklenen materyalden kavramları ve aralarındaki ilişkileri (ön koşul, parçası, karıştırılan vb.) çıkarır.
  - `answer_question`: Ders asistanı. Önce BM25 ile materyalde arama yapılır (RAG), model yalnızca bulunan kaynaklardan cevap verir ve kullandığı kaynakları belirtir.
  - `evaluate_explanation`: Öğrencinin anlatımını her kriter kavramı için ayrı değerlendirir.
  - `generate_follow_up` / `evaluate_answer`: Belirsiz kalan bir kavram için tek bir takip sorusu üretir ve cevabı değerlendirir.
  - `generate_transfer_task`: Kavramı yeni bir senaryoda uygulatan kısa bir görev yazar.
  - Model dışı karar mekanizmaları: öğrenme yolu sıralaması (ön koşullar ve kanıtlara göre kural tabanlı), ilerleme karşılaştırması ve topluluk toplulaştırması.
- **Çok Adımlı Akış:**
  1. Öğrenci bir kavramı kendi sözleriyle anlatır -> ilgili kaynak parçaları aranır ve model, kavramın kriterlerine göre anlatımı değerlendirir.
  2. Sunucu her bulguyu doğrular: öğrenciden alıntı yoksa ya da alıntı öğrencinin metninde geçmiyorsa bulgu "emin değiliz"e indirilir; bahsedilmeyen kavram yanlış sayılmaz.
  3. Belirsiz bir bulgu varsa agent tek bir takip sorusu sorar ve cevabı değerlendirir.
  4. Agent yeni bir senaryo (transfer görevi) üretir ve cevabı değerlendirir.
  5. Sonuç doğrulanır; geri bildirim, "sıradaki hamleler" ve öğrenme yolu güncellenir, kullanıcıya sunulur.
- **Dil:** Model, öğrencinin yazdığı dilde (Türkçe ya da İngilizce) cevap verir. Arayüz TR/EN geçişini destekler.

## Teknoloji Yığını ve Sunucu Yayını

- **Frontend:** React 18 + TypeScript + Vite, react-router, kendi CSS tasarım sistemi.
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic (router -> service -> repository katmanları), Anthropic SDK.
- **Veritabanı:** MySQL 8 (testlerde SQLite).
- **Deploy Yöntemi:** Docker Compose (MySQL + backend + Nginx ile sunulan frontend). Nginx, `/api` isteklerini backend'e yönlendirir.
- **Kullanılan Hazır Template / Starter / MCP (varsa):** Hazır template kullanılmadı.

## Kurulum ve Çalıştırma (Lokal)

1. `.env.example` dosyasını `.env` olarak kopyalayıp gerekli anahtarları girin (`MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD` yalnızca harf ve rakam, `JWT_SECRET`, `ANTHROPIC_API_KEY`).
2. Bağımlılıkları yükleyin ve uygulamayı başlatın:
   - Docker ile (önerilen): `docker compose up --build` komutundan sonra uygulama `http://localhost:8080`, API dokümanı `http://localhost:8000/docs` adresinde açılır. Veritabanı tabloları otomatik oluşturulur.
   - Docker olmadan:
     - Backend: `cd backend`, `pip install -r requirements.txt`, `alembic upgrade head`, `uvicorn app.main:app --reload`
     - Frontend: `cd frontend`, `npm install`, `npm run dev` (`http://localhost:5173`)
   - Demo verisi (isteğe bağlı): `docker compose exec backend python -m app.seed` (yeniden kurmak için `--reset` ekleyin).
   - Testler: `cd backend`, `pip install -r requirements-dev.txt`, `pytest`

## Bilinen Kısıtlar (varsa)

- Materyaller PDF (metin tabanlı), PPTX, TXT ve MD olabilir. Taranmış (görsel) PDF'ler desteklenmez, çünkü OCR yoktur.
- Ders asistanında arama anahtar kelime tabanlıdır (BM25), anlam tabanlı değildir. Materyalde hiçbir kelimesi geçmeyen bir soru "alakasız" diye cevaplanır.
- Topluluk görünümü, aynı üniversite ve bölümden en az 3 öğrenci paylaşım yapınca görünür; daha azında hiçbir şey gösterilmez. Sadece sayılar paylaşılır, isim ya da öğrencinin yazdığı metin paylaşılmaz.
- Günlük analiz grafiği günleri UTC'ye göre ayırır; Türkiye saatiyle gece 00:00-03:00 arası çalışma bir önceki güne yazılabilir.
- Modelin dil davranışı (Türkçe soruya Türkçe cevap) prompt ile sağlanır; gerçek modelle her durumda garanti edilmez.
