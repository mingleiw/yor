declare const console: { log: (...a: unknown[]) => void };
import { lisp_eval } from './p06';
const S = (s: string) => lisp_eval([...s].map((c) => BigInt(c.charCodeAt(0))));
for (const [open, close] of [['(- ', ')'], ['(if ', ' 1 1)'], ['(begin ', ')'], ['(- 0 ', ')']]) {
  const pre = '(define (f) ';
  const tail = '(f)';
  let k = 0;
  while (pre.length + (k + 1) * (open.length + close.length) + tail.length + 1 + 4 <= 300) k++;
  const src = pre + open.repeat(k) + tail + close.repeat(k) + ')(f)';
  console.log(open, k, src.length, S(src).join(','));
}
// let nesting inside lambda
{
  let body = '(f)';
  let s = '';
  for (let k = 0; ; k++) { const nb = '(let () ' + body + ')'; s = '(define (f) ' + nb + ')(f)'; if (s.length > 300) break; body = nb; }
  s = '(define (f) ' + body + ')(f)';
  console.log('let', s.length, S(s).join(','));
}
