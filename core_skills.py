import random
# rand_list =

# list_comprehension_below_10 =

# list_comprehension_below_10 =

##Create a list of 10 random numbers between 1 and 20.

rand_list = [random.randint(1,20) for i in range(10)]
print(rand_list)
# Filter Numbers Below 10 (List Comprehension)

list_comprehension_below_10 = [num for num in rand_list if num < 10]
print(list_comprehension_below_10)
# Filter Numbers Below 10 (Using filter)

list_filter_below_10 = list(filter(lambda x:x<10,rand_list))
print(list_filter_below_10)