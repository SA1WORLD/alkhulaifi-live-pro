# ALKHULAIFI LIVE PRO V5.0 FINAL
ارفع محتويات المجلد إلى مستودع GitHub الحالي واستبدل الملفات القديمة. لا تحذف متغيرات FOOTBALL_DATA_TOKEN وADMIN_PASSWORD. أضف SECRET_KEY عشوائياً قوياً وثابتاً في Render. Build: pip install -r requirements.txt. Start: gunicorn app:app. استخدم قرصاً دائماً مع DATABASE_PATH يشير إلى ملف SQLite عليه؛ النسخة المجانية قد تفقد البيانات عند إعادة النشر. خذ نسخة احتياطية قبل التحديث.

المباريات والترتيب والهدافون والتشكيلات والإحصائيات حسب تغطية football-data.org. لا توجد بيانات مؤكدة للقنوات والمعلقين والملخصات. ربط المشاهدة بمعرف المباراة يتم من الإدارة؛ لا يوجد مزود بث تلقائي. المشغل يدعم HLS وMP4 حسب CORS وحقوق المصدر؛ جودة HLS عند توفر مستويات. الاشتراكات تصنيف إداري فقط دون دفع أو حماية محتوى مدفوع. التنبيهات لتغير نتيجة المفضلة أثناء فتح الصفحة فقط. الإعلان مساحة غير مفعلة. الحسابات نموذج أولي دون تحقق بريد أو استعادة كلمة مرور أو تحديد محاولات الدخول؛ لا تستخدمه للإطلاق العام قبل إضافة هذه الضوابط ومراجعة الأمان. لا توجد مصادر بث مرفقة. لا ترفع الأسرار إلى GitHub.


صفحات المباراة المستقلة /match/ID تدعم الأحداث والإحصائيات والتشكيلات والترتيب والهدافين والمشاهدة. القناة والمعلق والملعب يمكن ضبطها من الإدارة. الشعارات بلا خلفية CSS؛ الصور ذات الخلفية المدمجة تحتاج أصلاً شفافاً.

### beIN SPORTS 1
Set BEIN_1_URL in Render Environment to the authorized HTTPS M3U playlist or direct HLS URL. In admin match metadata set channel to beIN SPORTS 1 for each confirmed match. The button appears only on matching records. Playlist entries must be named beIN SPORTS 1 (or supported normalized equivalent). Browser playback requires HLS and CORS support. The selected stream URL is visible to viewers; the original playlist is not embedded in frontend code.
