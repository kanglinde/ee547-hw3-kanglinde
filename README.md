name: Harry Kang

email: lindekan@usc.edu

Problem 1

-   The original data(csv files) has two repeated stop_name "5th / Colorado" which can only be distinguished by their slightly different latitude and longitude in stops.csv. To fix the problem of not being able to distinguishing them in other files, I have renamed the two stops as "5th / Colorado 1" and "5th / Colorado 2."

Problem 2

-   Since "curl" command is not able to handle spaces in urls, when using urls with spaces, replace spaces with '%20' (which will be converted to space on server). An example would be when querying papers using author 'Thomas G. Dietterich', use 'Thomas%20G.%20Dietterich' in url instead.
