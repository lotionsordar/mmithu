# অনলাইন ছবি গ্যালারি

## Render-এ চালু করার নিয়ম
১. GitHub-এ নতুন private repository তৈরি করুন। এই ZIP আনজিপ করে ভেতরের index.html, server.py, render.yaml ও README.md সরাসরি repository-তে আপলোড করুন।
২. Render.com-এ অ্যাকাউন্ট খুলে New > Blueprint থেকে GitHub repository যুক্ত করুন। render.yaml অনুযায়ী service তৈরি করুন।
৩. এই সেটআপে স্থায়ী ডিস্কসহ paid Starter service লাগে; মূল্য দেখে অনুমোদন দিন। Deploy শেষ হলে Render-এর HTTPS URL খুলুন।
৪. প্রথমবার সাইন আপে নাম (৩–৩২ অক্ষর, সংখ্যা বা underscore) ও অন্তত ৮ অক্ষরের পাসওয়ার্ড দিন। অন্য ডিভাইসে একই URL-এ লগইন করলে ছবি পাওয়া যাবে।

স্থানীয় পরীক্ষা: python server.py ; http://localhost:8000

ডাটাবেস /var/data/gallery.db-এ থাকে (হোস্টিংয়ে)। ব্যাকআপ রাখুন। পুরোনো ব্রাউজারের ছবি স্বয়ংক্রিয়ভাবে আসে না।
এটি প্রাথমিক সংস্করণ: পাবলিক ব্যবহারের আগে লগইন রেট লিমিট, স্টোরেজ কোটা, পাসওয়ার্ড রিসেট ও নিরাপত্তা পর্যালোচনা প্রয়োজন।
