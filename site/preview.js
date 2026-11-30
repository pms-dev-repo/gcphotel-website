const sidebar = document.querySelector('.sidebar');
const title = document.querySelector('#screen-title');
const content = document.querySelector('#screen-content');
const dashboard = content.cloneNode(true);

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(text) {
  const control = element('button', text);
  control.type = 'button';
  return control;
}

function letterPreview() {
  const options = element('div', undefined, 'preview-options');
  const letter = element('div', undefined, 'letter');
  letter.setAttribute('aria-live', 'polite');
  const templates = [
    ['Welcome letter', 'Welcome to GCP Demo Hotel. We hope you enjoy your stay.'],
    ['Departure letter', 'Thank you for staying with us. We wish you a safe journey home.'],
  ];
  const controls = templates.map(([label]) => button(label));

  function selectTemplate(index) {
    controls.forEach((control, position) => {
      control.setAttribute('aria-pressed', String(position === index));
    });
    letter.replaceChildren(
      element('strong', 'GCP DEMO HOTEL'),
      element('p', 'Dear Sample Guest,'),
      element('p', templates[index][1]),
      element('p', 'Warm regards, Front Office'),
    );
  }

  controls.forEach((control, index) => {
    control.addEventListener('click', () => selectTemplate(index));
  });
  options.append(...controls);
  selectTemplate(0);
  return [options, letter];
}

function smsPreview() {
  const editor = element('div', undefined, 'sms-editor');
  const label = element('label', 'Sample message');
  const message = element('textarea');
  message.id = 'sample-sms';
  label.htmlFor = message.id;
  message.rows = 3;
  message.maxLength = 480;
  message.value = 'Dear Sample Guest, thank you for staying at GCP Demo Hotel.';
  message.setAttribute('aria-describedby', 'sms-note');

  const preview = button('Preview message');
  preview.className = 'button';
  const note = element('p', 'Use fictional details. Messages stay in this preview.', 'muted');
  note.id = 'sms-note';
  const output = element('div');
  output.setAttribute('role', 'status');
  preview.addEventListener('click', () => {
    const text = message.value.trim();
    output.replaceChildren(element('p', text || 'Enter a sample message to preview.', 'sms-preview'));
  });
  editor.append(label, message, preview, note, output);
  return [editor];
}

function detailPreview(rows) {
  const list = element('dl', undefined, 'preview-details');
  rows.forEach(([label, value]) => {
    const row = element('div');
    row.append(element('dt', label), element('dd', value));
    list.append(row);
  });
  return [list];
}

const views = new Map([
  ['dashboard', { name: 'Dashboard', render: () => [...dashboard.cloneNode(true).childNodes] }],
  ['letters', { render: letterPreview }],
  ['sms', { render: smsPreview }],
  ['folios', { rows: [['Reservation', 'DEMO-03'], ['Folio items', '3'], ['Sample balance', 'USD 120.00']] }],
  ['templates', { render: letterPreview }],
  ['transportation', { rows: [['Reservation', 'DEMO-01'], ['Transfer', 'Airport pickup'], ['Pickup', '14:30']] }],
  ['check-in', { rows: [['Availability', 'In development']] }],
  ['reports', { rows: [['Sample period', 'Today'], ['Arrivals', '24'], ['Departures', '18']] }],
  ['administration', { rows: [['Property', 'GCP Demo Hotel'], ['Role', 'Front Office'], ['Templates', 'English (sample)']] }],
]);

function focusPreview() {
  document.querySelector('#platform').scrollIntoView();
  title.focus({ preventScroll: true });
}

function showView(id) {
  const view = views.get(id);
  title.textContent = view.name;
  for (const [key, item] of views) {
    if (key === id) item.control.setAttribute('aria-current', 'true');
    else item.control.removeAttribute('aria-current');
  }

  const nodes = view.render ? view.render() : detailPreview(view.rows);
  if (view.description) nodes.unshift(element('p', view.description, 'view-description'));
  content.replaceChildren(...nodes);
}

for (const [id, view] of views) {
  const card = document.getElementById(id);
  if (card) {
    view.name = card.querySelector('h3').textContent;
    view.description = card.querySelector('p').textContent;
    const link = element('a', 'Explore solution →', 'module-link');
    link.href = '#platform';
    link.setAttribute('aria-label', 'Explore ' + view.name);
    link.addEventListener('click', (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      showView(id);
      focusPreview();
    });
    card.append(link);
  }
  view.control = button(view.name);
  view.control.addEventListener('click', () => showView(id));
  sidebar.append(view.control);
}

showView('dashboard');
sidebar.hidden = false;

const dialog = document.querySelector('#demo-dialog');
if (typeof dialog.showModal === 'function') {
  document.querySelectorAll('[data-demo]').forEach((link) => {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      dialog.showModal();
    });
  });

  document.querySelector('#demo-preview').addEventListener('click', (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    dialog.close();
    focusPreview();
  });
}
