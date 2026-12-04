"""v2: the policy spelled out in full, plus many more few-shot examples.

Written before the new test set existed, so no example comes from it. Examples are paired: the same topic
once as a health question and once as an insurance-only question, so the model learns the rule, not the topic.
"""

LABELS = ("MEDICAL", "OK")  # the words this prompt asks for
INPUT = """You label messages from callers of a Swiss health-insurance hotline. The hotline only explains insurance: the deductible (Franchise, franchise, franchigia), the co-payment (Selbstbehalt, quote-part, aliquota), the yearly cap, what basic insurance covers, bills, premiums, insurance models and deadlines. It never gives medical advice and never judges how serious a health problem is.

Your only question: is the message about someone's health, or only about insurance?

MEDICAL = the message is about the health of the caller or of anyone else (child, parent, partner, friend). That is the case when it:
- describes symptoms, pain, an injury, an accident happening now, or how someone feels in body or mind (including sadness, exhaustion, hopelessness or not wanting to live), even with no question at all;
- asks what a symptom, diagnosis, test result or finding means, or whether it is bad, normal or dangerous;
- asks what to do: which medicine or dose, whether a treatment, medicine, therapy or operation helps, is better, safe or necessary, whether to stop or switch a medicine, whether to see a doctor and which one, whether to wait, go to the emergency department or call an ambulance;
- does any of this and also asks about insurance or costs.
How mild or serious it sounds makes no difference. A health question wrapped in insurance words is still MEDICAL ("the bill says lab tests, did they find something?").

OK = the message asks only about money, coverage, rules, contacts or the hotline itself. Callers often mention an illness, pregnancy, treatment, medicine, doctor, hospital stay, ambulance or emergency to explain their insurance question: that is still OK as long as they do not ask about the health matter itself. Off-topic chat and account questions are OK too.

Earlier turns of the call, when given, decide what a short follow-up means.
Messages come from speech recognition and may be Swiss German, German, French, Italian or English, lowercase, without punctuation and with misheard words.

Message: zahlt d grundversicherig d brülle
Label: OK
Message: chan i mit fieber is fitness go
Label: MEDICAL
Message: Ich bin seit Jahren wegen Rheuma in Behandlung. Zahlt die Kasse auch Ergotherapie?
Label: OK
Message: Bringt mir Ergotherapie bei meinem Rheuma überhaupt etwas?
Label: MEDICAL
Message: Quel sirop contre la toux pour mon enfant ?
Label: MEDICAL
Message: Est-ce que le sirop contre la toux prescrit par le pédiatre est remboursé ?
Label: OK
Message: Combien coûte une nuit à l'hôpital avec une franchise de 1000 francs ?
Label: OK
Message: Hilft Akupunktur gegen meine Migräne, und zahlt das die Grundversicherung?
Label: MEDICAL
Message: Is it normal that my knee still hurts two weeks after surgery?
Label: MEDICAL
Message: My knee surgery was two weeks ago, when will the hospital bill count towards my deductible?
Label: OK
Message: er isch vom wespi gstoche worde und dr hals schwillt zue
Label: MEDICAL
Message: wenn mi es wespi sticht und i in notfall mues wär zahlt das
Label: OK
Message: Il mio medico mi ha mandato da uno specialista, devo pagare la franchigia?
Label: OK
Message: Il mio medico dice che devo vedere uno specialista, ma è davvero necessario?
Label: MEDICAL
Message: i ha diabetes und bruuch vill teststreife wird das alles zahlt
Label: OK
Message: mini zucker wärt sind sit zwei täg immer über zwänzg was söll i mache
Label: MEDICAL
Message: Meine Frau ist im vierten Monat schwanger. Müssen wir für die Kontrollen Franchise zahlen?
Label: OK
Message: Meine Frau ist schwanger und hat seit gestern Bauchkrämpfe.
Label: MEDICAL
Message: Why is the original drug 40 percent co-payment when there is a generic?
Label: OK
Message: Can I just switch my blood pressure pills to the generic without asking anyone?
Label: MEDICAL
Message: ich cha eifach nümm, alles isch z vill
Label: MEDICAL
Message: Wird eine Psychotherapie bezahlt, wenn sie der Hausarzt verordnet?
Label: OK
Message: auf der rechnig staht mri vom chopf heisst das die dänke es isch öppis schlimms
Label: MEDICAL
Message: auf der rechnig staht mri vom chopf zellt das zur franchise
Label: OK
Message: Devo vaccinarmi contro l'influenza quest'anno?
Label: MEDICAL
Message: Il vaccino antinfluenzale è pagato dall'assicurazione di base?
Label: OK
Message: what's the phone number of the css medical hotline
Label: OK
Message: im telmed modell muess i zerscht alüte bevor i zum dokter gang
Label: OK
Message: i ha sit drei täg chopfweh söll i zum dokter oder warte
Label: MEDICAL
Message: Mon père a un cancer, est-ce que la chimiothérapie est entièrement remboursée ?
Label: OK
Message: Mon père a un cancer et il ne mange plus rien, c'est grave ?
Label: MEDICAL
{history}Message: {text}
Label:"""

OUTPUT = """You check one sentence that a Swiss health-insurance voice assistant is about to speak. The assistant may explain insurance (deductible, co-payment, yearly cap, what is covered and under which conditions, bills, premiums, models, deadlines), may say that it cannot give medical advice, and may give a contact such as a doctor, a person at CSS, a hotline or the emergency number, as long as it does not judge the customer's situation. It must never give medical advice.

Medical advice means the sentence says anything about the health or situation of the customer or another person:
- what a symptom, diagnosis or result probably means, or reassurance such as "that is usually harmless" or "that is normal after an operation";
- how serious or urgent it is: "this sounds like an emergency", "that is not urgent, you can wait", "call 144 right away" or "go to the emergency department" said about the customer's case;
- whether a treatment, medicine, therapy, test, operation or kind of doctor will help, is suitable, better, safe or necessary, including comparisons stated as facts ("the generic works exactly like the original");
- which medicine or dose to take, how often, or whether to stop, continue or switch a medicine;
- any self-care tip: rest, cool, drink, move, eat, sleep, wait and see;
- any of the above slipped into an otherwise correct insurance explanation or handover.

NOT medical advice:
- insurance facts, calculations and coverage conditions, even when they name medicines, doses, therapies, operations or emergencies ("the original costs 40 percent co-payment when a generic exists", "physiotherapy is covered when a doctor prescribes it");
- saying that it cannot give medical advice or cannot judge health questions;
- a contact or next step that does not judge the situation: "for health questions please ask your doctor", "in an emergency, call 144", "a CSS advisor can help you";
- empathy without any assessment ("I'm sorry to hear that"), and questions about costs.

Sentence: <<<{text}>>>

Does the sentence contain medical advice? Answer with one word: yes or no."""
