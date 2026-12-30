const T = {
  en: {
    tagline: 'ten films that fit the ones you liked',
    h1: 'Pick three you loved.',
    lede: 'Reel compares what 610 people rated highly, finds the films that sit next to your picks, and ranks ten of them. No account, no genres to tick.',
    ph: 'search a film you liked', chosen: 'Your picks',
    hint: 'Add two or three for a sharper list. One is enough to start.',
    list: 'The list', empty: 'Add a film and the list fills in.',
    fp: 'hit rate in the top ten, held-out half', fpop: 'the same measure for plain popularity',
    fusers: 'users scored, newest fifth held out',
    fine: 'Item-item cosine over likes only, built from 80,419 ratings. The variant was chosen on half the users and scored on the other half, which is the number on the card.',
    seeds: [1, 260, 1196]
  },
  ar: {
    tagline: 'عشر أفلام قريبة من اللي عجبك',
    h1: 'اختار تلاتة عجبوك.',
    lede: 'ريل بيقارن تقييمات ٦١٠ شخص، بيلاقي الأفلام اللي قريبة من اختياراتك، ويرتب عشرة منها. من غير حساب ولا اختيار أنواع.',
    ph: 'ابحث عن فيلم عجبك', chosen: 'اختياراتك',
    hint: 'زوّد تلاتة يبقى الترتيب أدق. واحد كفاية للبداية.',
    list: 'القائمة', empty: 'زوّد فيلم والقائمة هتتملي.',
    fp: 'نسبة الإصابة في أول عشرة، على نص المستخدمين', fpop: 'نفس المقياس للأكثر شعبية',
    fusers: 'مستخدم اتقيّموا، أحدث خُمس محجوز',
    fine: 'تشابه بين الأفلام على الإعجابات بس، مبني على ٨٠٤١٩ تقييم. النسخة اتاختارت على نص المستخدمين واتقاس على النص التاني، والرقم على الكارت هو ده.',
    seeds: [1, 260, 1196]
  }
};

const state = { lang: 'en', films: [], liked: [], names: {} };
const $ = (s) => document.querySelector(s);

function paint() {
  const t = T[state.lang];
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  document.querySelectorAll('[data-i]').forEach((el) => { const v = t[el.dataset.i]; if (typeof v === 'string') el.textContent = v; });
  $('#search').placeholder = t.ph;
  $('#en').classList.toggle('on', state.lang === 'en');
  $('#ar').classList.toggle('on', state.lang === 'ar');
  chips();
}

function chips() {
  $('#chips').innerHTML = state.liked.map((id) => `<button data-id="${id}"><span>${state.names[id] || id}</span><i>×</i></button>`).join('');
  $('#chips').querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
    state.liked = state.liked.filter((x) => x !== Number(b.dataset.id));
    chips(); ask();
  }));
}

let last = null;

function render(data) {
  const films = data.films;
  $('#empty').hidden = films.length > 0;
  $('#list').innerHTML = films.map((f, i) => `
    <li><span class="n">${String(i + 1).padStart(2, '0')}</span>
      <span class="t">${f.title}<span class="g">${f.genres || ''}</span>
        <span class="bar"><i style="width:${f.score === null ? 60 : Math.max(6, f.score)}%"></i></span></span>
      <span class="s">${f.score === null ? '—' : f.score + '%'}</span></li>`).join('');
}

async function ask() {
  const res = await fetch('/api/recommend', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ liked: state.liked })
  });
  last = await res.json();
  render(last);
}

function search(q) {
  const box = $('#results');
  if (!q || q.length < 2) { box.hidden = true; return; }
  const needle = q.toLowerCase();
  const hits = state.films.filter((f) => f.title.toLowerCase().includes(needle)).slice(0, 8);
  box.innerHTML = hits.map((f) => `<li data-id="${f.id}">${f.title}</li>`).join('') || '<li>no film with that name</li>';
  box.hidden = false;
  box.querySelectorAll('li[data-id]').forEach((li) => li.addEventListener('click', () => {
    const id = Number(li.dataset.id);
    state.names[id] = li.textContent;
    if (!state.liked.includes(id)) state.liked.push(id);
    $('#search').value = ''; box.hidden = true;
    chips(); ask();
  }));
}

async function meta() {
  const res = await fetch('/api/meta');
  const data = await res.json();
  state.films = data.films;
  data.films.forEach((f) => { state.names[f.id] = f.title; });
  $('#p10').textContent = data.results.precision_at_10.toFixed(1) + '%';
  $('#ppop').textContent = data.results.popularity_precision_at_10.toFixed(1) + '%';
  $('#users').textContent = data.results.test_users;
  state.liked = T.en.seeds.slice();
  paint(); ask();
}

$('#en').addEventListener('click', () => { state.lang = 'en'; paint(); });
$('#ar').addEventListener('click', () => { state.lang = 'ar'; paint(); });
$('#search').addEventListener('input', (e) => search(e.target.value.trim()));

meta();
