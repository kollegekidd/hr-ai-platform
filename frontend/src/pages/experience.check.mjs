import assert from 'node:assert/strict';
import { evidence } from './experience.mjs';

const check = (resume_text, window = '12') =>
  evidence({resume_text}, 'Kubernetes', window, new Date(2026, 5, 15));
const task = '\nНастроил Kubernetes';
assert.ok(check('январь 2025 – настоящее время'+task));
assert.ok(check('01.2024 - 07.2025'+task));
assert.equal(check('01.2024 - 06.2025'+task), null);
assert.ok(check('01.2024 - 06.2025'+task,'24'));
assert.ok(check('2024 - 2025'+task,'24'));
for (const text of [
  'Навыки: Kubernetes', '2024 - 2025'+task, '2027 - 2028'+task,
  '08.2025 - 07.2025'+task, '2024 - present\nНе работал с Kubernetes',
  '2024 - present\nКурсы'+task, '2024 - present, 2023 - 2025'+task,
  '13.2025 - present'+task,
]) {
  assert.equal(check(text), null, text);
  assert.ok(check(text,'unknown'), text);
}
