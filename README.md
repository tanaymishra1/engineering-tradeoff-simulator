# Engineering Trade-Off Simulator

A Python program I wrote to compare design options. You rate each design on speed, torque and cost, pick how much each one matters, and it ranks them with a score out of 100.

I got the idea from robotics, where making one thing better usually makes something else worse. I also wanted practice writing classes in Python.

## How to run

All you need is Python 3.9 or newer.

```
python main.py
```

Enter a weight for speed, torque and cost (any numbers, like 2, 2, 1). Then you can add rules a design has to meet, like cost <= 6 or speed >= 7, or type n to skip. Last, rate each design from 1 to 10. A higher cost rating means a more expensive design.

## How it works

The weights get scaled so they add up to 1. Each design gets a raw score: speed and torque times their weights, minus cost times its weight. If torque is under 5, the design loses a point and fails the torque check. When the designs get ranked, any design that fails the torque check goes below every design that passes, even if its score is higher.

You can also add your own constraints. A design that breaks one keeps its score, but it's marked "Fails your constraints", the output lists which rule it broke, and it ranks below every design that passes. I chose this over taking points off because there's no fair number of points for "too expensive", and in real design work an option that breaks a hard requirement is out no matter how good the rest of it is. It also keeps the score out of 100 the same as in the web version.

The raw score then becomes a score out of 100. 0 is the worst design possible with your weights (speed 1, torque 1, cost 10) and 100 is the best (10, 10, 1). 75 or more counts as well-balanced and 50 or more as acceptable.

The first version just used the raw score with a cutoff of 6 for "well-balanced". With equal weights the best possible score was about 6.3, so almost nothing ever got that rating. Switching to a score out of 100 fixed that.

Design focus shows which property adds the most to the score once your weights are applied. Speed and torque count as their rating times their weight. Cost counts as how cheap the design is (11 minus the cost rating, so a cost of 1 counts as 10) times its weight. If the top two are within 5% of each other, the design is called balanced. The first version compared the raw ratings instead, so an expensive design with speed 10, torque 10 and cost 8 got called "cost-efficient" just because 8 was its lowest number. The web version uses the same rule.

After ranking, the program also finds the Pareto frontier: the designs that no other design dominates. One design dominates another if it's at least as good on speed, torque and cost and better on at least one. A dominated design can never have the top score, whatever weights you pick, so the weights only decide between designs on the frontier. The output lists the frontier at the end and says which designs dominate each one that isn't on it. Only designs that pass the torque rule and all your constraints are compared, since a design you'd never pick shouldn't push a valid one off the frontier. If no design passes, all of them are compared.

Last, the program checks how much 1st place depends on your weights. For each weight, it tries every value from 0 to 1 in steps of 0.01, keeps the other two weights in the same ratio to each other, and reports the range where the same design stays 1st. A narrow range means the winner depends a lot on exactly how you set that weight. A range from 0 to 1 means that weight doesn't change the winner at all.

## Tests

```
pip install -r requirements.txt
pytest
```

The tests check the scoring, the torque rule, the ranking, the design focus, the place names (1st, 2nd, 11th, 21st and so on) that inputs like "nan" get rejected, that blank or repeated design names get rejected, the constraints, the Pareto frontier (including a check on 300 random sets of designs that the top score is always on the frontier), the weight check, and one run of the whole program with made-up answers. GitHub runs them on every push.

## What I learned

How to combine several ratings into one weighted score, and how to sort a list of objects by one of their values.

When I came back to clean it up, I learned why global variables make code hard to test. I moved the weights into a parameter, put the program inside a main() function, and gave names to numbers like the minimum torque so the code says what they mean. I also found out my place names were wrong past 20, since it printed "21th".

## To do

- Save weight presets for different goals

There's also a web version with sliders, a chart and the same constraints: [engineering-tradeoff-visualizer](https://github.com/tanaymishra1/engineering-tradeoff-visualizer).

MIT license.
