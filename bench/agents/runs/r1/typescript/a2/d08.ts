export function balanced(s: bigint[]): boolean {
  const stack: bigint[] = [];
  for (const c of s) {
    if (c === 40n || c === 91n || c === 123n) {
      stack.push(c);
    } else if (c === 41n || c === 93n || c === 125n) {
      const want = c === 41n ? 40n : c === 93n ? 91n : 123n;
      if (stack.length === 0 || stack[stack.length - 1] !== want) return false;
      stack.pop();
    }
  }
  return stack.length === 0;
}
