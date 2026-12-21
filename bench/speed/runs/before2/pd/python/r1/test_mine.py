from p05 import packet_rx
from p06 import lisp_eval


def P(t, seq, data=()):
    data = list(data)
    s = t + 2 * seq + 3 * len(data) + sum((i + 4) * d for i, d in enumerate(data))
    return [t, seq, len(data)] + data + [s % 251]


def test_p05():
    assert packet_rx([]) == [0] * 10
    assert packet_rx(P(1, 0, [5]) + P(2, 1)) == [1, 0, 0, 0, 0, 0, 0, 0, 1, 5, 2, 1, 2]
    assert packet_rx(P(1, 1) + P(1, 0)) == [0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 2]
    assert packet_rx([1, 0]) == [-1, 0]
    assert packet_rx(P(1, 0) + [2, 0, 1, 0]) == [-1, 1]
    assert packet_rx(P(1, 0) + [4]) == [-1, 1]
    assert packet_rx(P(1, 0, [256]) ) == [-1, 0]
    assert packet_rx([1, 0, 0, 0]) == [0, 1, 0, 0, 0, 0, 0, 0, 0, 0]
    assert packet_rx(P(1, 0) + P(1, 0)) == [0, 0, 1, 0, 0, 0, 0, 0, 0, 2, 1, 1]
    assert packet_rx(P(3, 5)) == [0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 5]
    s = P(1, 1) + P(1, 2) + P(1, 3) + P(1, 4) + P(1, 5) + P(1, 0)
    assert packet_rx(s) == [0, 0, 0, 0, 1, 0, 0, 0, 0, 6, 0, 0, 0, 0, 0, 5]
    assert packet_rx(P(1, 20)) == [0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0]
    assert packet_rx(P(2, 0) + P(1, 1)) == [1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1]
    # wraparound
    assert packet_rx(P(3, 255) + P(1, 255, [7]) + P(1, 0, [8])) == [0, 0, 0, 0, 0, 0, 1, 0, 2, 7, 8, 3, 255, 0, 1]


def L(s):
    return lisp_eval([ord(c) for c in s])


def test_p06():
    assert L("") == [0]
    assert L("(print 1)") == [0, 1]
    assert L("(print (+ 1 2))") == [0, 3]
    assert L("(define (f n) (if (< n 2) n (+ (f (- n 1)) (f (- n 2))))) (print (f 10))") == [0, 55]
    assert L(")") == [-1, 0]
    assert L("(") == [-1, 1]
    assert L("(print A)") == [-1, 7]
    assert L("(()") == [-1, 3]
    assert L("abc") == [1]
    assert L("12abc") == [1]
    assert L("9999999999999") == [-1, 0]
    assert L("-1000000000000") == [0]
    assert L("(define (f n) (f n)) (f 1)") == [7]
    assert L("(define (g n) (if (= n 0) 0 (begin (g (- n 1)) (g (- n 1))))) (g 11)") == [8]
    assert L("(print (/ -7 2)) (print (mod -7 2)) (print (mod 7 -2))") == [0, -3, -1, 1]
    assert L("(print (/ 1 0))") == [4]
    assert L("(* 1000000000000 1000000000000)") == [5]
    assert L("(begin)") == [6]
    assert L("()") == [6]
    assert L("(if 1 2)") == [6]
    assert L("(print (lambda (x) x))") == [2]
    assert L("((lambda (x) x))") == [3]
    assert L("(1 2)") == [2]
    assert L("(print define)") == [6]
    assert L("(begin (define x 1))") == [6]
    assert L("(let ((x 2) (y 3)) (print (* x y)))") == [0, 6]
    assert L("(define (mk a) (lambda (b) (+ a b))) (print ((mk 3) 4))") == [0, 7]
    assert L("(define (p n) (if (= n 0) 0 (begin (print n) (p (- n 1))))) (p 31)") == [9] + list(range(31, 1, -1))
    assert L("; hi\n(print 5)") == [0, 5]
    assert L("(print 1) (print x)") == [1, 1]
    assert L("(print (- 5))") == [0, -5]
    assert L("(if (lambda () 1) 1 2)") == [2]
    assert L("(define x 5) (define (f) x) (define x 6) (print (f))") == [0, 6]
    assert L("(print (+ 1))") == [3]
    assert L("(print 1 2)") == [3]
    # deep nesting through recursion
    body = "(+ 1 " * 40 + "(f (- n 1))" + ")" * 40
    prog = "(define (f n) (if (= n 0) 0 " + body + "))(print (f 98))"
    assert len(prog) <= 400
    assert L(prog) == [0, 98 * 40]


def test_p06_more():
    assert L("(lambda (x x) x)") == [6]
    assert L("(let ((x 1) (x 2)) x)") == [6]
    assert L("(define (f) (define y 1)) (print 3) (f)") == [6, 3]
    assert L("(define m (- (- 0 1000000000000) 1))") == [0]
    big = "(define a (* 1000000 1000000)) (define b (* a 9223372)) (print (- (- 0 b) 1))"
    assert L(big) == [0, -9223372000000000001] or L(big) == [5]
    assert L("(define lo (- (- 0 (* 3037000499 3037000499)) 1))(print lo)") == [0, -9223372030926249002]
    assert L("(print (mod 5 0))") == [4]
    assert L("(print (= 3 3) (< 3 2))") == [3]
    assert L("(print (= 3 3)) (print (< 3 2))") == [0, 1, 0]
    assert L("(print (let () 4))") == [0, 4]
    assert L("(print ((lambda () 9)))") == [0, 9]
    assert L("(define + 7) (print +)") == [0, 7]
    assert L("(print x") == [-1, 8]
    assert L("(print #)") == [-1, 7]
    assert L("(print 1);)\n") == [0, 1]
    assert L("(print -) ") == [2]
    assert L("(if 0 1 (print 2))") == [0, 2]
    assert L("(define (f n) (f n)) (f)") == [3]

    m = "(* -4294967296 2147483648)"
    assert L("(print " + m + ")") == [0, -(2**63)]
    assert L("(* 4294967296 2147483648)") == [5]
    assert L("(- " + m + ")") == [5]
    assert L("(/ " + m + " -1)") == [5]
    assert L("(print (mod " + m + " -1))") == [0, 0]
    assert L("(print (- " + m + " 1))") == [5]
