def fibonacci(n):
    """Compute the nth Fibonacci number"""
    if n <= 0:
        return 0
    elif n == 1:
        return 1
    else:
        a, b = 0, 1
        for _ in range(2, n + 1):
            a, b = b, a + b
        return b


# Calculate and print the 40th Fibonacci number
result = fibonacci(40)
print(f"The 40th Fibonacci number is: {result}")
