declare const console: { log: (...a: unknown[]) => void };
import { lisp_eval } from './p06';
import { packet_rx } from './p05';
const S = (s: string) => lisp_eval([...s].map((c) => BigInt(c.charCodeAt(0)))).join(',');
const P = (xs: number[]) => packet_rx(xs.map((x) => BigInt(x))).join(',');
const cases: [string, string][] = [
  [S('(1 (print 5))'), '2,5'],
  [S('(define x 1) (let ((x 2) (y x)) (print y))'), '0,1'],
  [S('(define (f a) a) (f (print 1) (print 2))'), '3,1,2'],
  [S('((lambda () 7))(print ((lambda (x y) (* x y)) 3 4))'), '0,12'],
  [S('(lambda (x x) 1)'), '6'],
  [S('(define (f x x) 1)'), '6'],
  [S('(define (f) (define y 1)) (print 1) (f)'), '6,1'],
  [S('(if 0 (define y 1) (print 2))'), '0,2'],
  [S('(begin)'), '6'],
  [S('(print (begin 1 2 3))'), '0,3'],
  [S('(print (mod -9223372036854775807 -1))'), '-1,7'],
  [S('(define big (* 3037000499 3037000499)) (print (+ big 1))'), '0,9223372030926249002'],
  [S('(print (- (- 0 (* 3037000499 3037000500)) (* 3037000499 3037000500)))'), '5'],
  [S('(let () (print 4))'), '0,4'],
  [S('(define (f n) (if (= n 0) 0 (f (- n 1)))) (print (f 99))'), '0,0'],
  [S('(define (f n) (if (= n 0) 0 (f (- n 1)))) (print (f 100))'), '7'],
  [S('(foo'), '-1,4'],
  [S('a) b$'), '-1,1'],
  [S('(x) $'), '-1,4'],
  [S(''), '0'],
  [S('(print (< 1 2)) (print (= 2 3))'), '0,1,0'],
  [S('(define f +) (print (f 2 3)) (print (- 3 (- 2)))'), '0,5,5'],
  [S('(define (g) (lambda)) (g)'), '6'],
  [S('(if (lambda () 1) 1 2)'), '2'],
  [S('(print lambda)'), '6'],
  [S('(let ((x 1) (if 2)) x)'), '6'],
  [P([1, -1, 0, 0]), '-1,0'],
  [P([1, 0, 1, 256, 0]), '-1,0'],
  [P([1, 0, 0, -1]), '0,1,0,0,0,0,0,0,0,0'],
  [P([3, 5, 0, 13, 1, 5, 0, 16]), '0,0,0,0,0,0,1,0,0,2,5,6'],
];
let bad = 0;
cases.forEach(([g, e], i) => { if (g !== e) { bad++; console.log('FAIL', i, g, 'exp', e); } });
console.log(bad ? bad + ' fail' : 'MORE OK');
