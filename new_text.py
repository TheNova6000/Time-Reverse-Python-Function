from reverse_time import reverse_time, run_reversed, transform_source

# Example 1: Using the @reverse_time decorator
@reverse_time
def simple_function():
    if a > 0:
        print("first line a is greater than 0")
    else:
        print("first line a is not greater than 0")
    a = int(input("Enter a number: "))
    print("Second line")

print("Example 1: Using @reverse_time decorator")
simple_function()
print()
