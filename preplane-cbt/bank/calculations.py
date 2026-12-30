"""Deterministic numerical items. The answer position is shuffled when a paper starts."""
from math import gcd


def quantitative():
    def item(subject, topic, stem, values, why):
        return dict(subject=subject,topic=topic,stem=stem,choices=[str(x) for x in values],correct=0,explanation=why)

    for k in range(4):
        def maths(topic, question, value, step, reason):
            return item('Mathematics',topic,question,[value,value+step,value-step,value+3*step],reason)
        a,b,c=3+k,8+2*k,5+3*k
        yield maths('Algebra',f'Solve {a}x + {b} = {a*c+b}.',c,1,f'Subtract {b}, then divide {a*c} by {a}.')
        yield maths('Geometry',f'A triangle has base {b} cm and perpendicular height {c} cm. Find its area in cm².',
                    b*c//2,c,f'Area = base × height ÷ 2 = {b} × {c} ÷ 2 = {b*c//2}.')
        yield maths('Sequences',f'Find term {c} of the sequence {b}, {a+b}, {2*a+b}, … with a constant difference.',
                    b+(c-1)*a,a,f'Add the common difference {a} to {b} exactly {c-1} times.')
        yield maths('Statistics',f'The mean of four numbers is {b}. Three are {a}, {b} and {c}. Find the fourth.',
                    3*b-a-c,2,f'The total is {4*b}. Subtract {a+b+c}, the sum of the known values.')
        yield maths('Percentages',f'A bag costs ₦{b*1000}. What is its price after a {c}% discount?',
                    b*(1000-10*c),100,f'Keep {100-c}% of ₦{b*1000}. Multiply the original price by {(100-c)/100:g}.')
        yield maths('Number',f'Find the least common multiple of {a} and {b}.',a*b//gcd(a,b),a,
                    f'The greatest common divisor is {gcd(a,b)}. Divide the product {a*b} by this divisor.')
        yield maths('Geometry',f'A circular track has radius {7*a} m. Use π = 22/7. What is one lap in metres?',
                    44*a,22,f'The circumference is 2πr = 2 × 22/7 × {7*a}.')
        yield maths('Algebra',f'If x + y = {a+b} and x − y = {b-a}, find xy.',a*b,a,
                    f'Adding the equations gives 2x = {2*b}. Hence x = {b}, y = {a}, and xy = {a*b}.')
        yield maths('Number',f'A fund of ₦{(a+2)*500} is shared in the ratio 2 to {a}. How many naira is the larger share?',
                    a*500,250,f'Each of the {a+2} parts is ₦500. The larger share takes {a} parts.')
        yield maths('Functions',f'If f(x) = x² − {a}x + 1, evaluate f({b}).',
                    b*b-a*b+1,a,f'Substitution gives {b*b} − {a*b} + 1.')
        yield maths('Probability',f'One card is chosen at random from cards numbered 1 to {b*5}. How many outcomes are multiples of 5?',
                    b,1,f'The multiples are 5, 10, …, {b*5}. Divide the final number by 5.')
        yield maths('Indices',f'Find x if 2ˣ × 2³ = {2**(a+3)}.',a,1,f'The right side is 2 raised to {a+3}. Equate exponents and subtract 3.')
        def physics(topic, question, value, unit, reason):
            return item('Physics',topic,question,[f'{x} {unit}' for x in (value,value*2,value+1,value*3)],reason)
        yield physics('Mechanics',f'A {a} kg cart accelerates at {b} m/s². Find the net force.',a*b,'N',f'F = ma = {a} × {b} N.')
        yield physics('Waves',f'A wave has frequency {c} Hz and wavelength {a} m. Find its speed.',c*a,'m/s',f'Wave speed is frequency times wavelength, {c} × {a}.')
        yield physics('Electricity',f'A {b} Ω resistor carries {a} A. Find the voltage across it.',a*b,'V',f'Ohm’s law gives V = IR = {a} × {b}.')
        yield physics('Energy',f'A motor does {b*c} J of work in {c} seconds. Find its average power.',b,'W',f'Power = work divided by time = {b*c}/{c}.')
        yield physics('Mechanics',f'A runner covers {a*b} m in {b} seconds. Find the average speed.',a,'m/s',f'Divide {a*b} m by {b} s.')
        yield physics('Energy',f'Find the kinetic energy of a {b} kg ball travelling at {a} m/s.',b*a*a//2,'J',f'Kinetic energy = ½mv² = ½ × {b} × {a*a}.')
        yield physics('Matter',f'A block has mass {c*b} g and volume {b} cm³. What is its density?',c,'g/cm³',f'Density = mass/volume = {c*b}/{b}.')
        yield physics('Electricity',f'A steady current of {a} A flows for {c} seconds. Find the charge transferred.',a*c,'C',f'Charge equals current multiplied by time, {a} × {c}.')
        yield physics('Thermal physics',f'Find the heat needed to warm {a} kg of a metal by {c} K. Its specific heat capacity is 400 J/(kg K).',
                      a*c*400,'J',f'Q = mcΔT = {a} × 400 × {c}.')
        yield physics('Mechanics',f'A {b*a} N force acts normally on an area of {a} m². Find the pressure.',b,'Pa',f'Pressure equals normal force divided by area, {a*b}/{a}.')
        yield physics('Waves',f'A sound echo returns after {2*a} s. Speed of sound is 340 m/s. Find the distance to the wall.',
                      340*a,'m',f'The sound makes a round trip. Distance = 340 × {2*a} ÷ 2.')
        yield physics('Electricity',f'Two identical resistors of {b} Ω are in parallel. Find their combined resistance.',
                      b//2,'Ω',f'Two equal resistors in parallel have half the individual resistance, {b}/2.')
