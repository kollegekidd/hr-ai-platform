const months = ['янв jan','фев feb','мар mar','апр apr','май мая may','июн jun','июл jul','авг aug','сен sep','окт oct','ноя nov','дек dec'];
const date = String.raw`(?:(?:0?[1-9]|1[0-2])[./]|(?:${months.flatMap(m=>m.split(" ")).join("|")})(?:[a-zа-яё]*)\.?\s+)?(?:19|20)\d{2}`;
const period = new RegExp('('+date+')\\s*(?:[-–—\\u00ad]|по|to)\\s*('+date+'|настоящее время|present|н\\.\\s*в\\.|сейчас)', 'iu');
const actions = /(?:внедр|работал|администрир|проектир|поддержив|обслужив|настро|настраив|разраб|автоматиз|управля|создал|сопровож|вёл|вела|планир|тестир|использова|мигрир|перев[её]л|оптимиз|постро|проводил|отвечал|built|designed|implemented|developed|deployed|maintained|managed|configured|migrated|led\b)/iu;
const negative = /(?:^|[^\p{L}])(?:не|нет|без|никогда|no|not|never|without|didn't)(?!\p{L})/iu;
function point(value, now) {
  const year = value.match(/(?:19|20)\d{2}$/);
  if (!year) return [now,now];
  const prefix = value.slice(0,-4).trim().toLowerCase();
  const first = Number(year[0])*12;
  if (!prefix) return [first,first+11];
  const month = parseInt(prefix,10) || months.findIndex(m=>m.split(' ').some(s=>prefix.startsWith(s)))+1;
  return [first+month-1,first+month-1];
}

export function evidence(person, skill, filter, today=new Date()) {
  const now = today.getFullYear()*12 + today.getMonth();
  const cutoff = now - Number(filter) + 1;
  if (!skill.trim()) return null;
  const word = skill.trim().replace(/[.*+?^$()|[\]\\]/g,'\\$&');
  const contains = new RegExp('(?:^|[^\\p{L}\\d])'+word+'(?![\\p{L}\\d])','iu');
  const rows = (person.resume_text || '').split(/\r?\n/);
  let range, pending = false, found = false;
  for (const line of rows) {
    const dates = line.match(period);
    if (/^\s*(навыки|ключевые навыки|образование|курсы|skills|education|summary|опыт работы|work experience|сертификаты|о себе)(?:\s|:|$)/iu.test(line)) range = null;
    if (dates) range = period.test(line.slice(dates.index + dates[0].length)) ||
      /[\d./]$/.test(line.slice(0,dates.index)) ? null : dates;
    if (!contains.test(line)) continue;
    if (!range || !actions.test(line) || negative.test(line)) { pending=true; continue; }
    const [start] = point(range[1],now);
    const [end,latest] = point(range[2],now);
    const ambiguous = [12,24,36].some(n => end < now-n+1 && latest >= now-n+1);
    if (start>latest || start>now || end>now || (filter==='unknown' && ambiguous)) {
      pending=true;
      continue;
    }
    found=true;
    if (filter!=='unknown' && end>=cutoff)
      return range[0]+' · '+line.trim();
  }
  if (filter==='unknown' && !found && (pending || person.skills?.some(s=>contains.test(s))))
    return 'Нужен пример задачи с датой';
  return null;
}
