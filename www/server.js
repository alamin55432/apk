const express = require('express');
const path = require('path');
const poems = require('./poems.json');
const app = express();

app.use(express.json());
app.use((req, res, next) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, x-client-id, x-auth-token, X-Api-Key');
  next();
});

// 1) Daily Poem API (?category=desher|islamic|prokritir|samajik)
app.get('/api/daily-poem', (req, res) => {
  const { category } = req.query;
  const filteredPoems = category
    ? poems.filter(p => p.category.toLowerCase() === String(category).toLowerCase())
    : poems;

  if (filteredPoems.length === 0) {
    return res.status(404).json({ error: 'No poems found for this category' });
  }

  // Deterministic index based on UTC day so it updates once every 24 hours
  const daysSinceEpoch = Math.floor(Date.now() / (1000 * 60 * 60 * 24));
  const dailyPoem = filteredPoems[daysSinceEpoch % filteredPoems.length];

  res.json({
    date: new Date().toISOString().split('T')[0],
    category: category || 'all',
    poem: dailyPoem
  });
});

// 2) Quran Exam API (?topic=horof|harakat|sakin|tanveen|madd&count=10)
const EXAM_BANK = [
  { topic: 'horof', q: 'আরবি ভাষায় মোট হরফ কয়টি?', opts: ['২৮টি', '২৯টি', '৩০টি', '২৭টি'], ans: '২৯টি', pronTarget: 'اقْرَأْ بِاسْمِ رَبِّكَ' },
  { topic: 'horof', q: 'নিচের কোনটি সবসময় মোটা (পুর) হরফ?', opts: ['ب', 'خ', 'ت', 'س'], ans: 'خ', pronTarget: 'خَلَقَ' },
  { topic: 'harakat', q: 'হরকত কয়টি?', opts: ['২টি', '৩টি', '৪টি', '৫টি'], ans: '৩টি', pronTarget: 'بَ بِ بُ' },
  { topic: 'sakin', q: 'সাকিন বা যজম যুক্ত হরফ কীভাবে পড়তে হয়?', opts: ['টেনে', 'আগের হরফের সাথে মিলিয়ে থেমে', 'দুইবার', 'ছাড়িয়ে'], ans: 'আগের হরফের সাথে মিলিয়ে থেমে', pronTarget: 'قُلْ' },
  { topic: 'tanveen', q: 'দুই যবর, দুই যের ও দুই পেশকে কী বলে?', opts: ['হরকত', 'তাশদীদ', 'তানভীন', 'মাদ'], ans: 'তানভীন', pronTarget: 'قُرْآنًا عَرَبِيًّا' },
  { topic: 'tashdeed', q: 'তাশদীদ যুক্ত হরফ কয়বার উচ্চারিত হয়?', opts: ['১ বার', '২ বার', '৩ বার', '৪ বার'], ans: '২ বার', pronTarget: 'رَبِّكَ' },
  { topic: 'madd', q: 'মাদ্দের হরফ কয়টি?', opts: ['২টি', '৩টি', '৪টি', '৫টি'], ans: '৩টি', pronTarget: 'الْقُرْآنَ' },
  { topic: 'waqf', q: 'গোল তা (ة)-তে ওয়াকফ করলে কী হয়?', opts: ['বা সাকিন', 'হা সাকিন', 'তা সাকিন', 'মীম সাকিন'], ans: 'হা সাকিন', pronTarget: 'رَحْمَةً' },
  { topic: 'qalqalah', q: 'কলকলার হরফ কয়টি?', opts: ['৩টি', '৪টি', '৫টি', '৬টি'], ans: '৫টি', pronTarget: 'اقْرَأْ' },
  { topic: 'noon', q: 'নুন সাকিনের পর ইখফার হরফ এলে কীভাবে পড়তে হয়?', opts: ['স্পষ্ট করে', 'গুন্নাহসহ গোপন করে', 'পরিবর্তন করে', 'থেমে'], ans: 'গুন্নাহসহ গোপন করে', pronTarget: 'أَنزَلْنَاهُ' }
];

app.get('/api/quran-exam', (req, res) => {
  const { topic } = req.query;
  const count = Math.max(1, Math.min(20, parseInt(req.query.count, 10) || 10));
  const pool = topic
    ? EXAM_BANK.filter(item => item.topic.toLowerCase() === String(topic).toLowerCase())
    : EXAM_BANK;
  const selected = (pool.length ? pool : EXAM_BANK).slice(0, count);

  res.json({
    date: new Date().toISOString().split('T')[0],
    topic: topic || 'all',
    total: selected.length,
    mcqs: selected.map((x, i) => ({ id: i + 1, q: x.q, opts: x.opts, ans: x.ans })),
    pronunciation: selected.map((x, i) => ({ id: i + 1, text: x.pronTarget, topic: x.topic }))
  });
});

app.use(express.static(path.join(__dirname)));

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`Boithokkhana API (Poem + Quran Exam) running on port ${PORT}`));
