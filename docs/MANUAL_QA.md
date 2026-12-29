# KaamKaHisaab | Manual test checklist

ZIP extract karein. Files ek-ek karke upload karein. Har check ke baad [ ] ko [x] karein. Sirf synthetic data use karein. Real password, document ya Network payload share na karein.

## 1. Account aur navigation
- [ ] Local app http://127.0.0.1:5173 kholein. Server band ho to README ka Local development setup follow karein. Docker setup ka URL http://127.0.0.1:37651 hai.
- [ ] Create account > unique username (jaise qa_rider_01) aur naya 10+ character password > Register. Email ki zaroorat nahi. Exact totals ke liye khaali account use karein.
- [ ] Settings khulni chahiye. Save se pehle Evidence par click aur refresh karein. Evidence hi dikhna chahiye. Overview, Reconcile, Reports aur Settings bhi kholein.
- [ ] Settings mein Delivery, English, INR, Asia/Kolkata select karke Save preferences karein.

## 2. CSV se settlement
- [ ] Evidence > Upload a slip or statement > 01-work.csv. Chaar pending rows milni chahiye. Overview par abhi koi accepted total nahi.
- [ ] Evidence mein Source se 01-work.csv chunein. JOB1 aur BON1 par Accept values karein. 80 tasks x INR 100 = 8,000. Target 75 poora hua, bonus 400. Expected 8,400.
- [ ] PAY1 accept karein. Received 7,150 aur difference 1,250. FUEL1 ko Reject karein. Difference 1,250 rehna chahiye.
- [ ] FUEL1 ka amount 250 confirm karke Accept values karein. Previous values dekhein. Deductions 250, difference 1,000.
- [ ] Reconcile > Rider-A expand karein. Calculation aur numbered source link check karein. Status Unexplained difference.

## 3. Report aur follow-up (payment add karne se pehle)
- [ ] Reports > PDF report aur CSV export kholein. Rider-A ka difference INR 1,000 verify karein. Settings mein draft language Hindi save karein. Reports mein Hindi draft check karein. Kuch send na karein.
- [ ] Open case > Next status reviewed > Supporting evidence 01-work.csv > Follow-up note "Checking payment" > Record update. Reload ke baad note rahe.

## 4. PDF se difference settle karein
- [ ] Evidence > 02-payment.pdf upload karein. Download original se slip verify karein. Upload se totals nahi badalne chahiye.
- [ ] Source mein PDF selected rakhein. Add record manually mein kind payment, currency INR, Date 2026-06-05, Settlement group Rider-A, Unique reference PAY2, Amount 1000 bharein.
- [ ] Save for review karein. Pending par difference 1,000 rahe. Accept values karein. Reconcile mein Expected 8,400, Received 8,150, Deductions 250, Difference 0 aur Matched check karein.
- [ ] Reports mein pehle wala case kholein. Next status resolved, PDF select karein, note "Payment verified" daal kar Record update karein. Dono notes dikhne chahiye.

## 5. Images, manual entry aur errors
- [ ] 03-scan.png aur 04-photo.jpg alag upload karein. Preview aur TEST3 / TEST4 check karein. OCR ke liye Tesseract eng+hin chahiye. Blank text par manual entry available hai. In rows ko accept na karein. Matched total same rahe.
- [ ] Source > New manual record > work, INR, 2026-06-06, group Trial, reference M1, rate 50, units 2, task. Save for review. Rate 55 karke Accept values karein. Trial expected 110. Previous values check karein. Reject karne par Trial total hatna chahiye.
- [ ] Wahi 01-work.csv dobara upload karein. Already uploaded aana chahiye. 06-invalid.csv mein negative amount hai. Upload reject ho aur totals na badlein.
- [ ] Sirf test image 04-photo.jpg par Delete pehle cancel karein, phir confirm karein. Source list se hatni chahiye.

## 6. Extra cases aur privacy
- [ ] 05-edge.csv upload karke sabhi 9 rows accept karein. Reconcile mein har group alag check karein.
  - B | 2 hours x 100.25 = INR 200.50. Target 3 unmet. Payment 210.50. Difference -10.
  - C | INR 300 work, payment missing. Missing evidence.
  - D | USD 20 expected aur received. Matched. INR totals se alag.
  - E | Duplicate W5 sirf ek baar count ho. INR 100 received, difference 0, Review references.
- [ ] Sign out karein. Dusra fresh account banayein. Pehle account ki files aur cases nahi dikhne chahiye. Pehle account mein sign in karke data verify karein.
- [ ] Alag demo check ke liye sign out > Explore synthetic demo. June W3 difference 1,250 se fuel adjustment accept karne par 1,000. Reset demo se fresh demo milega.
- [ ] Optional AI suggestion skip karein jab tak external processing ki consent na ho. Live provider is checklist mein verify nahi hua.

Upload limit 5 MiB per file, 500 CSV rows, PDF 1-5 pages. CSV ko spreadsheet mein re-save karne se date format badal sakta hai. Original files use karein.
