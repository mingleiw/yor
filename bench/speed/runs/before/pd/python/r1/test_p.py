from p05 import packet_rx
from p06 import lisp_eval


def L(s):
    return lisp_eval([ord(c) for c in s])


def d0(s):  # DATA n=0
    return [1, s, 0, (1 + 2 * s) % 251]


def test_p05_basic():
    assert packet_rx([]) == [0] * 10
    assert packet_rx([1, 0, 1, 5, 24]) == [0, 0, 0, 0, 0, 0, 0, 0, 1, 5, 1, 1]
    assert packet_rx([1, 0, 1, 5, 25]) == [0, 1, 0, 0, 0, 0, 0, 0, 0, 0]


def test_p05_malformed():
    assert packet_rx([1, 0, 1, 5]) == [-1, 0]
    assert packet_rx([1, 0, 1, 5, 24, 4]) == [-1, 1]
    assert packet_rx([2, 0, 1, 5, 9]) == [-1, 0]
    assert packet_rx([1, 256, 0, 0]) == [-1, 0]
    assert packet_rx([1, 0, 9, 0]) == [-1, 0]
    assert packet_rx([1, 0, 1, 256, 0]) == [-1, 0]
    assert packet_rx([1, 0, 0, 1, 1]) == [-1, 1]
    assert packet_rx([1, 0, 0]) == [-1, 0]
    assert packet_rx([1, 0, 1, 5, 24, -1, 0, 0, 0]) == [-1, 1]


def test_p05_fin_late():
    assert packet_rx([2, 0, 0, 2]) == [1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1]
    assert packet_rx([2, 0, 0, 2] + d0(1)) == [1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1]


def test_p05_reorder():
    assert packet_rx(d0(1) + d0(0)) == [0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 2]


def test_p05_rst_dup_oow():
    st = [3, 250, 0, 1] + [1, 249, 0, 248] + [1, 2, 0, 5]
    assert packet_rx(st) == [0, 0, 1, 1, 0, 0, 1, 0, 0, 3, 250, 250, 250]


def test_p05_full_dup():
    st = d0(1) + d0(2) + d0(3) + d0(4) + d0(5) + d0(1) + d0(0)
    r = packet_rx(st)
    assert r == [0, 0, 1, 0, 1, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 5]


def test_p05_fin_in_buffer():
    # FIN seq1 buffered, DATA seq2 buffered, DATA seq0 -> deliver 0, FIN closes, buffer cleared
    st = [2, 1, 0, 4] + [1, 2, 1, 7, (1 + 4 + 3 + 28) % 251] + [1, 0, 1, 9, (1 + 3 + 36) % 251]
    assert packet_rx(st) == [1, 0, 0, 0, 0, 0, 0, 0, 1, 9, 3, 0, 0, 2]


def test_p05_wrap():
    st = [3, 255, 0, (3 + 510) % 251] + d0(255) + d0(0)
    assert packet_rx(st) == [0, 0, 0, 0, 0, 0, 1, 0, 0, 3, 255, 0, 1]


def test_lisp_syntax():
    assert L("") == [0]
    assert L(")") == [-1, 0]
    assert L("(") == [-1, 1]
    assert L("(print 1") == [-1, 8]
    assert L("abc$") == [-1, 0]
    assert L("(print 1) X") == [-1, 10]
    assert L("10000000000000") == [-1, 0]
    assert L("1000000000000 -1000000000000") == [0]
    assert L("; hi ) (\n(print 1)") == [0, 1]
    assert L("(print 1))") == [-1, 9]
    assert L("( )x$ (") == [-1, 3]


def test_lisp_basic():
    assert L("(print 1)") == [0, 1]
    assert L("(print (+ 1 2))") == [0, 3]
    assert L("(print (/ 7 -2)) (print (mod 7 -2)) (print (mod -7 2)) (print (- 5))") == [0, -3, 1, -1, -5]
    assert L("(print (< 1 2)) (print (= 1 2))") == [0, 1, 0]
    assert L("(/ 1 0)") == [4]
    assert L("(mod 1 0)") == [4]
    assert L("(* 1000000000000 1000000000000)") == [5]
    assert L("(define a (* 2147483648 2147483648)) (define m (* (- a) 2)) (print 1) (- m)") == [5, 1]
    assert L("(define a (* 2147483648 2147483648)) (define m (* (- a) 2)) (/ m -1)") == [5]
    assert L("(define a (* 2147483648 2147483648)) (define m (* (- a) 2)) (print (mod m -1))") == [0, 0]


def test_lisp_forms():
    assert L("(begin)") == [6]
    assert L("(if 1 2)") == [6]
    assert L("()") == [6]
    assert L("(print if)") == [6]
    assert L("x") == [1]
    assert L("(begin (define x 1))") == [6]
    assert L("(let ((x 1) (y 2)) (print (+ x y)))") == [0, 3]
    assert L("(let () (print 5))") == [0, 5]
    assert L("(let ((x 1) (x 2)) x)") == [6]
    assert L("(let ((x 1)) (let ((x 2) (y x)) (print y)))") == [0, 1]
    assert L("(define (mk a) (lambda (b) (+ a b))) (print ((mk 3) 4))") == [0, 7]
    assert L("(define (f) y) (define y 5) (print (f))") == [0, 5]
    assert L("(if + 1 2)") == [2]
    assert L("(5 1)") == [2]
    assert L("((lambda (x) x))") == [3]
    assert L("(print 1 2)") == [3]
    assert L("(print +)") == [2]
    assert L("-5a") == [1]
    assert L("(print 1) (print x)") == [1, 1]
    assert L("(define p print) (p 4)") == [0, 4]
    assert L("(define + 3) (print +)") == [0, 3]
    assert L("(lambda (x x) 1)") == [6]
    assert L("(define (if) 1)") == [6]
    assert L("(if 0 (define x 1) (print 2))") == [0, 2]


def test_lisp_limits():
    f = "(define (f n) (if (< n 1) 0 (+ n (f (- n 1))))) "
    assert L(f + "(print (f 10))") == [0, 55]
    assert L(f + "(print (f 99))") == [0, 4950]
    assert L(f + "(print (f 100))") == [7]
    t = "(define (t d) (if (< d 1) 1 (+ (t (- d 1)) (t (- d 1))))) "
    assert L(t + "(print (t 9))") == [0, 512]
    assert L(t + "(print (t 9)) (print (t 9))") == [8, 512]
    assert L("(define (z n) (print n)) " + " ".join("(z %d)" % i for i in range(31))) == [9] + list(range(30))
    g = "(define (g) (g)) (g)"
    assert L(g) == [7]


def test_lisp_deep_nesting():
    s = "(define (f n) (if (< n 1) 0 " + "(+ 0 " * 60 + "(f (- n 1))" + ")" * 60 + ")) (print (f 99))"
    assert L(s) == [0, 0]


def test_lisp_overflow_edges():
    a = "(define a (* 2147483648 2147483648)) "
    assert L(a + "(print (* a 2))") == [5]
    assert L(a + "(print (+ (- (* a 2) 1) 0))") == [5]
    assert L(a + "(print (= (* (- a) 2) (- (* a -2))))") == [5]
    assert L(a + "(print (- (- (* (- a) 2)) 0))") == [5]
