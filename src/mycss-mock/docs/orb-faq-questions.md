# The 100 questions the orb has an explanation for

The questions customers of a Swiss health insurer ask most, in ten topics of ten. For each,
the orb plays a short series of figures while Cassie answers (see
`projects/voicebot-element/src/app/orb/figures/faq/`). The id of a question is its topic
plus its number, such as `deductible-03`.

Every fact shown must be true for Swiss basic insurance (KVG/LAMal) in 2026, or clearly
marked as a worked example ("Beispiel"). Where an answer depends on the person, the orb
shows the rule and Cassie offers to hand over to customer service; it never gives advice.

## 1. `deductible`: the deductible (Franchise)

1. What is a deductible?
2. Which deductible levels can I choose?
3. Which deductible pays off for me? (total yearly cost with a low and a high deductible, for low and high health costs)
4. Does the deductible start again every year?
5. How does the deductible change my premium?
6. Which deductibles are there for children?
7. Which costs do not count towards the deductible? (maternity, some prevention programmes)
8. How do I see how much of my deductible I have used? (myCSS app)
9. Can I change my deductible during the year?
10. I am treated in December and January: do I pay the deductible twice? (date of treatment counts)

## 2. `costshare`: co-payment, hospital contribution and who pays what

1. What is the co-payment (Selbstbehalt)?
2. Is there a limit to what I pay in a year? (CHF 700 adults, CHF 350 children, plus the deductible)
3. How much do I pay of a CHF 1'000 doctor's bill with a CHF 300 deductible? (CHF 370, insurer CHF 630)
4. What is the hospital contribution of CHF 15 a day, and who does not pay it?
5. Why do I pay more for some original medicines? (higher co-payment when a cheaper generic exists)
6. What is the most I can pay in a year with a CHF 2'500 deductible? (CHF 2'500 + CHF 700, premiums on top)
7. Do children pay a co-payment?
8. A bill arrives after the year has ended: which year does it count for?
9. Is the co-payment charged per bill or per year?
10. Why did my insurer send me a bill for my pharmacy costs? (tiers payant, then the participation bill)

## 3. `premiums`: premiums and premium reductions

1. How is my premium worked out? (region, age group, deductible, model, accident cover)
2. Why does my premium go up?
3. Can I get a premium reduction from my canton?
4. Why do premiums differ between cantons and regions?
5. Are premiums lower for children and young adults?
6. Can I save by leaving out accident cover? (employed 8 hours a week or more)
7. Can I pay my premiums once a year?
8. What happens if I do not pay my premiums? (reminder, debt collection)
9. How can I lower my premium?
10. When do I find out next year's premium? (premium notice by the end of October)

## 4. `switching`: changing insurer, model or deductible

1. When can I switch my basic insurance? (notice received by 30 November, new insurer from 1 January)
2. Can I switch in the middle of the year? (CHF 300 deductible, standard model: by 31 March for 30 June)
3. Do I lose anything when I switch basic insurer? (same benefits everywhere)
4. Can an insurer refuse me for basic insurance?
5. How do I cancel my basic insurance? (letter, confirmation of the new insurer, no gap)
6. Can I change my insurance model?
7. When can I raise or lower my deductible?
8. Can I keep my supplementary insurance when I switch basic insurer?
9. How do I cancel a supplementary insurance? (terms of the contract, notice period)
10. My premium notice came late: what now?

## 5. `models`: insurance models

1. Which insurance models are there?
2. How does the family doctor model work?
3. How does the telemedicine model work?
4. What is a health centre (HMO) model?
5. How much can I save with an alternative model?
6. What happens if I go straight to a specialist in the family doctor model?
7. Can I go straight to a gynaecologist or eye doctor?
8. What do I do in an emergency if I have an alternative model?
9. Which model fits me?
10. What is the standard model with free choice of doctor?

## 6. `coverage`: what basic insurance pays

1. What does basic insurance cover?
2. Are glasses and contact lenses covered? (children up to 18: up to CHF 180 a year)
3. Is the dentist covered?
4. Is physiotherapy covered? (on prescription, a series of sessions)
5. Is psychotherapy covered? (on a doctor's prescription)
6. Are medicines covered? (prescribed, on the list of covered medicines)
7. Are vaccinations and check-ups covered?
8. Is complementary medicine covered? (five methods by doctors with a qualification)
9. Is an ambulance covered? (50 %, up to CHF 500 a year; rescue up to CHF 5'000)
10. What does basic insurance not cover?

## 7. `supplementary`: supplementary insurance

1. What is supplementary insurance, and do I need it?
2. What is the difference between the general, semi-private and private ward?
3. Does a supplementary insurance pay for the dentist or braces?
4. Does a supplementary insurance pay for glasses for adults?
5. Are non-medical practitioners of complementary medicine covered?
6. Can I be refused for a supplementary insurance? (health questions, reservations)
7. Should I insure my baby before it is born?
8. Am I covered for travel and assistance abroad?
9. Does a supplementary insurance pay towards fitness and prevention?
10. Do I need a cost approval before a treatment or hospital stay?

## 8. `bills`: bills, refunds and service

1. How do I send in a bill? (photo in the myCSS app, or by post)
2. Who pays the doctor: me or the insurer? (tiers garant and tiers payant)
3. How long does a refund take?
4. Why was my bill not paid in full?
5. How do I read my statement of benefits?
6. Do I need to keep the original bills?
7. What is my insurance card for?
8. How do I change my address or bank details?
9. Where do I get the documents for my tax return?
10. How do I reach a person at customer service?

## 9. `life`: life events

1. I am pregnant: what does my insurance pay?
2. How do I insure my newborn? (within 3 months, covered from birth)
3. I am moving to another canton: what changes?
4. I am new in Switzerland: by when must I be insured? (within 3 months)
5. I am moving abroad: what happens to my insurance?
6. My child turns 19, or 26: what changes?
7. I am a student or young adult: how can I save?
8. I am retiring: what changes?
9. A family member has died: what happens to their insurance?
10. I start or stop working: what about accident cover?

## 10. `travel`: emergencies, accidents, hospital and abroad

1. What do I do in a medical emergency?
2. Am I covered on holiday in Europe? (European health insurance card)
3. Am I covered outside Europe? (up to twice the Swiss cost)
4. Who pays after an accident? (employer's accident insurance or health insurance)
5. Can I choose any hospital in Switzerland?
6. What do I do before a planned hospital stay?
7. Is a rehabilitation stay covered?
8. Is a planned treatment abroad covered?
9. Are rescue and repatriation covered?
10. Does my insurance pay for care at home (Spitex) or in a nursing home?
