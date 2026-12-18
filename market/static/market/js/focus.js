// Progressive enhancement only: every page works without JavaScript.
(function () {
  var root = document.documentElement;

  // theme toggle (class based, same as the Next.js shop)
  var t = document.getElementById('theme-toggle');
  if (t) t.addEventListener('click', function () {
    var dark = !root.classList.contains('dark');
    root.classList.toggle('dark', dark);
    try { localStorage.setItem('focus_theme', dark ? 'dark' : 'light'); } catch (e) {}
  });
  document.querySelectorAll('[data-theme-toggle]').forEach(function (b) {
    b.addEventListener('click', function () {
      var dark = !root.classList.contains('dark');
      root.classList.toggle('dark', dark);
      try { localStorage.setItem('focus_theme', dark ? 'dark' : 'light'); } catch (e) {}
    });
  });

  // search panel
  var toggle = document.getElementById('search-toggle');
  var panel = document.getElementById('search-panel');
  if (toggle && panel) {
    var q0 = document.getElementById('q');
    if (q0 && q0.value) { panel.classList.remove('hidden'); toggle.setAttribute('aria-expanded', 'true'); }
    toggle.addEventListener('click', function () {
      var open = panel.classList.toggle('hidden') === false;
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open && q0) q0.focus();
    });
  }


  // header menus (<details data-menu>): close on an outside click or Esc
  var menus = document.querySelectorAll('details[data-menu]');
  if (menus.length) {
    document.addEventListener('click', function (e) { menus.forEach(function (m) { if (m.open && !m.contains(e.target)) m.open = false; }); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') menus.forEach(function (m) { m.open = false; }); });
  }

  // a link ending in #restock-<id> (the seller home's «Орлого авах») opens that product's «Орлого» window right away
  if (location.hash.indexOf('#restock-') === 0) {
    document.querySelectorAll('details[data-open="' + location.hash.slice(1) + '"]').forEach(function (d) {
      d.open = true;
      if (d.offsetParent !== null) {   // the visible one (table on a computer, card on a phone)
        var add = d.querySelector('input[name="add"]');
        if (add) { add.focus({ preventScroll: true }); d.scrollIntoView({ block: 'center' }); }
      }
    });
  }

  // a comment box with a counter (0 / 500) under its right corner
  document.querySelectorAll('textarea[data-counter]').forEach(function (t) {
    var out = t.parentNode.querySelector('[data-counter-out]');
    if (!out) return;
    var show = function () { out.textContent = t.value.length + ' / ' + t.maxLength; };
    t.addEventListener('input', show); show();
  });

  // password fields: the eye button shows / hides what was typed
  document.querySelectorAll('[data-pw-toggle]').forEach(function (btn) {
    var field = btn.parentNode.querySelector('input');
    btn.hidden = false;
    btn.addEventListener('click', function () {
      var show = field.type === 'password';
      field.type = show ? 'text' : 'password';
      btn.setAttribute('aria-pressed', show ? 'true' : 'false');
      btn.setAttribute('aria-label', show ? 'Нууц үг нуух' : 'Нууц үг харах');
      btn.querySelector('[data-eye]').hidden = show;
      btn.querySelector('[data-eye-off]').hidden = !show;
      field.focus();
    });
  });

  // sign-in / sign-up forms: the same rules as the server, shown in red under the field as soon as it is left
  document.querySelectorAll('form[data-validate]').forEach(function (form) {
    function problem(input) {
      var v = input.value.trim();
      if (input.required && !v) return 'Энэ талбарыг бөглөнө үү.';
      if (input.dataset.check === 'phone' && v) {
        var d = v.replace(/\D/g, '');
        if (d.length === 11 && d.indexOf('976') === 0) d = d.slice(3);
        if (d.length !== 8) return input.dataset.msg;
      }
      if (input.minLength > 0 && v && input.value.length < input.minLength) return input.dataset.msg || ('Хамгийн багадаа ' + input.minLength + ' тэмдэгт.');
      if (input.type === 'number' && v !== '' && input.min !== '' && Number(v) < Number(input.min)) return input.dataset.msg || ('Хамгийн багадаа ' + input.min + '.');
      if (input.tagName === 'SELECT' && input.required && !input.value) return 'Жагсаалтаас сонгоно уу.';
      return '';
    }
    function show(input) {
      var box = input.closest('[data-field]');
      if (!box) return true;
      var out = box.querySelector('[data-error]'), help = box.querySelector('[data-help]');
      var msg = problem(input);
      out.textContent = msg;
      out.hidden = !msg;
      if (help) help.hidden = !!msg;
      input.setAttribute('aria-invalid', msg ? 'true' : 'false');
      input.classList.toggle('fld-bad', !!msg);
      return !msg;
    }
    var inputs = form.querySelectorAll('input:not([type=hidden]):not([type=radio]):not([type=checkbox]):not([type=file]), select[required], textarea[required]');
    // a radio group that must be answered (e.g. «Төлбөр сонгох»)
    var groups = form.querySelectorAll('[data-radio-required]');
    function showGroup(g) {
      var ok = !!g.querySelector('input[type=radio]:checked');
      var out = g.querySelector('[data-radio-error]');
      if (out) { out.textContent = ok ? '' : g.dataset.radioRequired; out.hidden = ok; }
      return ok;
    }
    groups.forEach(function (g) { g.addEventListener('change', function () { showGroup(g); }); });
    inputs.forEach(function (input) {
      input.addEventListener('blur', function () { if (input.value) show(input); });
      input.addEventListener('input', function () { if (input.getAttribute('aria-invalid') === 'true') show(input); });
      input.addEventListener('change', function () { if (input.getAttribute('aria-invalid') === 'true') show(input); });
    });
    form.addEventListener('submit', function (e) {
      var first = null;
      inputs.forEach(function (input) { if (!show(input) && !first) first = input; });
      groups.forEach(function (g) { if (!showGroup(g) && !first) first = g.querySelector('input[type=radio]:not(:disabled)'); });
      if (first) { e.preventDefault(); first.focus(); }
    });
  });

  // shop settings: the countryside fee shows only when the shop delivers there; the preview card follows the form
  document.querySelectorAll('[data-toggle]').forEach(function (box) {
    var target = document.querySelector('[data-shown-by="' + box.dataset.toggle + '"]');
    if (target) box.addEventListener('change', function () { target.hidden = !box.checked; });
  });
  var shown = function (k) { return document.querySelector('[data-show="' + k + '"]'); };
  var money = function (v) { return Number(v || 0).toLocaleString('en-US') + ' ₮'; };
  document.querySelectorAll('[data-preview]').forEach(function (input) {
    var update = function () {
      var k = input.dataset.preview, v = input.type === 'checkbox' ? input.checked : input.value.trim();
      if (k === 'name' && shown('name')) { shown('name').textContent = v || 'Дэлгүүрийн нэр'; shown('initial').textContent = (v || '?').charAt(0).toUpperCase(); }
      if (k === 'description' && shown('description')) shown('description').textContent = v || 'Олон төрлийн бараа';
      if (k === 'fee' && shown('fee')) shown('fee').textContent = Number(v) > 0 ? money(v) : 'үнэгүй';
      if (k === 'free' && shown('free')) { shown('free').textContent = money(v); shown('free-row').hidden = !(Number(v) > 0); }
      if (k === 'countryside' && shown('countryside')) shown('countryside').textContent = v ? 'Орон нутаг руу хүргэнэ' : 'Зөвхөн хот дотор';
    };
    input.addEventListener(input.type === 'checkbox' ? 'change' : 'input', update);
  });

  // a chosen picture shows in its box before saving, with the file's name where there is room for it
  document.querySelectorAll('[data-file]').forEach(function (wrap) {
    var input = wrap.querySelector('input[type=file]'), box = wrap.querySelector('[data-file-box]'), name = wrap.querySelector('[data-file-name]');
    if (!input || !box) return;
    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (!file) return;
      var img = document.createElement('img');
      img.alt = '';
      img.className = 'h-full w-full object-contain';
      img.src = URL.createObjectURL(file);
      box.replaceChildren(img);
      if (name) name.textContent = file.name;
    });
  });

  // search suggestions
  var input = document.getElementById('q');
  var box = document.getElementById('hints');
  if (input && box) {
    var timer;
    input.addEventListener('input', function () {
      clearTimeout(timer);
      var v = input.value.trim();
      if (!v) { box.hidden = true; box.innerHTML = ''; return; }
      timer = setTimeout(function () {
        fetch(box.dataset.url + '?q=' + encodeURIComponent(v), { headers: { Accept: 'application/json' } })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            box.innerHTML = '';
            // two groups, shops first, each under its own small heading
            [['store', 'Дэлгүүр', 'store'], ['product', 'Бараа', 'search']].forEach(function (g) {
              var rows = d.items.filter(function (it) { return it.kind === g[0]; });
              if (!rows.length) return;
              var head = document.createElement('li');
              head.className = 'hint-head';
              head.setAttribute('role', 'presentation');
              head.textContent = g[1];
              box.appendChild(head);
              rows.forEach(function (it) {
                var li = document.createElement('li');
                var a = document.createElement('a');
                a.href = it.url;
                a.setAttribute('role', 'option');
                a.className = 'flex w-full items-center gap-3 px-4 py-2 text-left text-sm text-slate-700 hover:bg-mk-tint hover:text-mk dark:text-slate-200 dark:hover:bg-slate-800';
                var ic = document.createElement('span');
                ic.className = g[0] === 'store'
                  ? 'flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-mk-soft text-[11px] font-bold text-mk'
                  : 'flex h-6 w-6 shrink-0 items-center justify-center text-slate-400';
                if (g[0] === 'store') ic.textContent = (it.label || '?').charAt(0).toUpperCase();
                else ic.innerHTML = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.34-4.34"/></svg>';
                var s = document.createElement('span');
                s.className = 'truncate';
                s.textContent = it.label;
                a.appendChild(ic);
                a.appendChild(s);
                li.appendChild(a);
                box.appendChild(li);
              });
            });
            box.hidden = d.items.length === 0;
          });
      }, 180);
    });
    document.addEventListener('click', function (e) { if (!box.contains(e.target) && e.target !== input) box.hidden = true; });
  }

  // quantity stepper on the product page
  document.querySelectorAll('[data-qty]').forEach(function (wrap) {
    var field = wrap.querySelector('input[name=quantity]');
    var out = wrap.querySelector('[data-qty-value]');
    var max = parseInt(wrap.dataset.max, 10) || 1;
    function set(n) {
      n = Math.max(1, Math.min(max, n));
      field.value = n;
      if (out) out.textContent = n;
      wrap.querySelector('[data-qty-minus]').disabled = n <= 1;
      wrap.querySelector('[data-qty-plus]').disabled = n >= max;
    }
    wrap.querySelector('[data-qty-minus]').addEventListener('click', function () { set(parseInt(field.value, 10) - 1); });
    wrap.querySelector('[data-qty-plus]').addEventListener('click', function () { set(parseInt(field.value, 10) + 1); });
    set(parseInt(field.value, 10) || 1);
  });

  // rating stars on the review forms
  document.querySelectorAll('[data-stars]').forEach(function (g) {
    var hidden = g.querySelector('input[name=rating]');
    var btns = g.querySelectorAll('button[data-v]');
    function paint(v) {
      btns.forEach(function (b) {
        var on = parseInt(b.dataset.v, 10) <= v;
        b.classList.toggle('text-mk', on);
        b.classList.toggle('text-slate-300', !on);
        b.setAttribute('aria-checked', parseInt(b.dataset.v, 10) === v ? 'true' : 'false');
      });
    }
    // nothing is chosen for the customer: "Илгээх" waits for a star
    var form = g.closest('form');
    var send = form && form.querySelector('[data-stars-submit]');
    var hint = form && form.querySelector('[data-stars-hint]');
    if (send && !hidden.value) send.disabled = true;
    btns.forEach(function (b) { b.addEventListener('click', function () {
      hidden.value = b.dataset.v; paint(parseInt(b.dataset.v, 10));
      if (send) send.disabled = false;
      if (hint) hint.textContent = ['', 'Муу', 'Дунд зэрэг', 'Боломжийн', 'Сайн', 'Маш сайн'][parseInt(b.dataset.v, 10)];
      if (hint) { hint.classList.remove('text-slate-400'); hint.classList.add('text-slate-900', 'dark:text-slate-100'); }
    }); });
    paint(parseInt(hidden.value, 10) || 0);
  });

  // toasts fade out by themselves
  document.querySelectorAll('[data-toast]').forEach(function (el) {
    var close = function () { el.remove(); };
    var btn = el.querySelector('[data-toast-close]');
    if (btn) btn.addEventListener('click', close);
    setTimeout(close, 4500);
  });

  // confirm destructive buttons
  document.querySelectorAll('form[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) { if (!window.confirm(f.dataset.confirm)) e.preventDefault(); });
  });
})();
