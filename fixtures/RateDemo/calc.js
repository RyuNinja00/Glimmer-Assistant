const el = id => document.getElementById(id);
el('calculate').onclick = () => {
  const grams = Number(el('grams').value);
  const hours = Number(el('hours').value);
  el('result').textContent = hours > 0 ? String(grams * 12 / hours) : 'Enter positive hours';
};
