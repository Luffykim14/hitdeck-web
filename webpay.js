/* W7 (2026-12-14) 홈페이지 웹 결제 — pay.html(결제)과 subscription.html(내 구독 관리)이 함께 쓰는 코드.
 * 결제대행: 토스페이먼츠 자동결제(빌링). 카드 정보는 토스 결제창에만 들어가고, 이 페이지와 우리 서버는 카드 번호를 받지 않는다.
 * 서버: Supabase Edge Function 'web-billing' (config · status · prepare · confirm · cancel · resume · change).
 * 히트덱 패드 앱(구글 플레이) 안에서는 결제 안내를 보여 주지 않는다 (구글 플레이 결제 정책). */
(function () {
  var SB_URL = 'https://oahaxkyxdwudkqyojzty.supabase.co', SB_KEY = 'sb_publishable_ajc97SWDGjNJJTI3UwGaUw_zPIsPGOS';
  var FN = SB_URL + '/functions/v1/web-billing';
  var TERMS_VERSION = '2026-12-16';   // 서버(web-billing)의 TERMS_VERSION과 같아야 한다

  /* ── 언어: ?lang= → 저장된 선택(hd_lang) → 브라우저 언어 ── */
  function pickLang() {
    try { var q = new URLSearchParams(location.search).get('lang'); if (q === 'ko' || q === 'en' || q === 'ja') { localStorage.setItem('hd_lang', q); return q; } } catch (e) { }
    try { var s = localStorage.getItem('hd_lang'); if (s === 'ko' || s === 'en' || s === 'ja') return s; } catch (e) { }
    var l = (navigator.language || 'ko').slice(0, 2).toLowerCase();
    return l === 'ko' ? 'ko' : (l === 'ja' ? 'ja' : 'en');
  }
  var LANG = pickLang();

  var D = {
    ko: {
      /* 공통 */
      standard: '스탠다드', pro: '프로', month: '월간', year: '연간',
      won: '{0}원', per_month: '월 {0}원', per_year: '연 {0}원', about_month: '월 {0}원꼴',
      kakao: '카카오로 로그인', google: '구글로 로그인', ms: 'Microsoft로 로그인',
      signed_as: '로그인한 계정', other_account: '다른 계정으로', test_banner: '시험 모드, 시험용 결제라 실제 출금 없음',
      in_app: '요금제는 앱의 요금제 화면에서 확인', loading: '불러오는 중…',
      net: '인터넷 연결 확인 후 다시 시도', generic: '잠시 뒤 다시 시도, 계속 안 되면 ad.sinabro@gmail.com 으로 문의',
      biz_h: '사업자 정보', biz_name: '상호', biz_ceo: '대표', biz_no: '사업자등록번호', biz_mail: '통신판매업 신고번호', biz_addr: '주소', biz_tel: '전화', biz_email: '이메일',
      tbd: '(판매 시작 전 표시 예정)', terms: '이용약관', refund: '환불 규정', privacy: '개인정보처리방침',
      /* 결제 페이지 */
      t_pay: '요금제 결제 | 히트덱', h_pay: '홈페이지에서 결제하기',
      lead_pay: '아이폰이나 PC만 써도 여기서 스탠다드·프로 결제 가능, 결제한 요금제는 같은 계정으로 로그인한 PC와 스마트폰에 함께 적용',
      not_ready: '웹 결제는 준비 중, 지금은 안드로이드 히트덱 패드 앱에서 결제 가능',
      s1: '1. 요금제 고르기', yearly_off: '연간 10% 할인', launch_note: '출시 기념가 · 2027년 3월 31일까지, 4월 1일부터 정상가 스탠다드 월 6,500원 · 프로 월 11,500원',
      s2: '2. 로그인', login_lead: 'PC·스마트폰에서 쓰는 히트덱 계정으로 로그인, 결제한 요금제는 이 계정에 저장',
      cancel_any: '언제든 해지', cancel_any2: '내 구독 관리에서 바로, 해지해도 결제한 기간 끝까지 사용',
      s3: '3. 결제 전 확인 사항',
      n_item: '상품', n_price: '결제 금액', n_first: '첫 결제', n_first_v: '카드 등록이 끝나면 바로', n_next: '다음 자동 결제',
      n_next_v: '{0} (그 뒤로 {1}마다 같은 날)', every_month: '한 달', every_year: '1년',
      notice1: '해지하기 전까지 고른 주기(한 달 또는 1년)마다 같은 금액을 등록한 카드로 자동 결제, 결제일에 해당하는 날짜가 없는 달(예: 31일)은 그달 마지막 날에 결제',
      notice2: '내 구독 관리 페이지에서 언제든 해지 가능, 해지해도 이미 결제한 기간이 끝날 때까지 그대로 사용',
      notice3: '결제 후 7일 안에 유료 기능을 쓰지 않았다면 전액 환불 가능, 연간 구독은 그 뒤에도 쓴 달 수만큼 월간 요금을 뺀 금액 환불',
      notice4: '무료 체험 중에 결제하면 오늘 바로 결제, 남은 체험 기간은 결제한 기간에 더해지지 않음',
      notice5: '카드 등록과 결제는 토스페이먼츠가 처리, 히트덱은 카드 번호를 받지 않음',
      agree: '위 내용과 이용약관·환불 규정 확인 및 자동 결제 동의',
      pay_btn: '카드 등록하고 {0} 결제하기', need_agree: '위 내용 확인 후 동의에 체크 필요',
      play_warn: '구글 플레이에서 이미 {0} 구독 결제 중, 웹에서도 결제하면 두 곳에서 따로 요금 청구, 그래도 결제 진행?',
      already: '이미 웹에서 결제한 구독이 있는 계정, 요금제 바꾸기와 해지는 내 구독 관리에서 가능', manage: '내 구독 관리',
      working: '결제 진행 중, 끝날 때까지 창 닫기 금지',
      done_h: '결제 완료', done_p: '이제 {0} {1} 요금제 사용 가능, 다음 결제일은 {2}. PC와 스마트폰에는 1~2분 안에 반영, 바로 안 바뀌면 앱을 껐다 다시 켜기',
      receipt: '영수증 보기',
      pending_p: '결제 결과 확인 중, 몇 분 뒤 내 구독 관리에서 확인, 두 번 결제되는 일은 없음',
      fail_h: '결제 실패', fail_card: '카드 등록 실패, {0}', fail_charge: '카드 등록은 완료, 결제는 거절됨, {0} 다른 카드로 다시 시도',
      fail_cancel: '결제 중단, 다시 하려면 아래에서 새로 시작', fail_expired: '시간 초과로 처음부터 다시 진행 필요',
      fail_login: '로그인이 풀린 상태, 다시 로그인한 뒤 처음부터 진행', retry: '다시 하기',
      /* 내 구독 관리 */
      t_sub: '내 구독 관리 | 히트덱', h_sub: '내 구독 관리',
      sub_login: '구독 확인은 로그인 후 가능',
      sub_none: '홈페이지에서 결제한 구독 없음', go_pay: '요금제 결제하러 가기',
      sub_play: '구글 플레이에서 결제한 구독은 플레이스토어에서 변경·해지', play_link: '플레이스토어 구독 관리 열기',
      st_active: '자동 결제 중', st_canceled: '해지함 (끝나는 날까지 사용)', st_past_due: '결제 실패, 다시 시도하는 중', st_ended: '끝남', st_refunded: '환불로 끝남', st_processing: '처리 중',
      l_plan: '요금제', l_state: '상태', l_period: '이용 기간', l_next: '다음 결제', l_card: '카드', l_none: '없음',
      next_v: '{0}, {1}',
      past_due_p: '{0} 결제가 되지 않아 유료 기능 멈춤, 하루 간격으로 3번까지 다시 시도, 카드를 바꾸려면 해지한 뒤 결제 페이지에서 다시 결제',
      change_h: '요금제 바꾸기', change_p: '올리기(스탠다드 → 프로, 월간 → 연간)는 바로 적용, 남은 기간 금액을 뺀 차액만 결제, 내리기는 다음 결제일부터 적용',
      change_btn: '바뀌는 내용 보기', same_plan: '지금 쓰는 요금제',
      quote_now: '지금 {0} 결제 후 바로 변경, 새 요금 {1}에서 남은 기간 {2}을 뺀 금액, 새 기간은 오늘부터 시작',
      quote_later: '{0}부터 {1} 요금으로 변경, 지금은 결제 없음',
      confirm_now: '{0} 결제하고 바꾸기', confirm_later: '다음 결제일부터 바꾸기',
      scheduled: '{0}부터 {1} {2}로 변경 예정', unschedule: '바꾸기 예약 취소',
      changed_now: '변경 완료, 새 기간은 {0}까지', changed_later: '예약 완료, {0}부터 변경', unscheduled: '변경 예약 취소 완료',
      cancel_h: '해지', cancel_p: '해지하면 {0} 이후로는 결제 없음, 그날부터 무료 기능만 사용, 만들어 둔 버튼과 프리셋은 그대로 유지',
      cancel_btn: '구독 해지', cancel_arm: '한 번 더 누르면 해지', canceled_ok: '해지 완료, {0}까지는 그대로 사용 가능', ended_ok: '구독 종료',
      resume_btn: '해지 취소 (자동 결제 다시 켜기)', resume_ok: '자동 결제 다시 켜짐, 다음 결제일은 {0}.',
      hist_h: '결제 내역', h_date: '결제일', h_item: '내용', h_amount: '금액', h_state: '상태',
      pay_done: '결제 완료', pay_canceled: '환불', pay_partial: '일부 환불 ({0})', k_first: '첫 결제', k_renewal: '자동 결제', k_upgrade: '요금제 올리기',
      refund_p: '환불 요청은 로그인한 계정과 결제일을 적어 ad.sinabro@gmail.com 으로, 기준은 환불 규정 참고'
    },
    en: {
      standard: 'Standard', pro: 'Pro', month: 'Monthly', year: 'Yearly',
      won: '₩{0}', per_month: '₩{0}/month', per_year: '₩{0}/year', about_month: 'about ₩{0}/month',
      kakao: 'Sign in with Kakao', google: 'Sign in with Google', ms: 'Sign in with Microsoft',
      signed_as: 'Signed in as', other_account: 'Use another account', test_banner: 'Test mode. These are test payments, so no real money is charged.',
      in_app: 'Please check plans on the plans screen in the app.', loading: 'Loading…',
      net: 'Please check your internet connection and try again.', generic: 'Please try again in a moment. If it keeps failing, email ad.sinabro@gmail.com.',
      biz_h: 'Business information', biz_name: 'Company', biz_ceo: 'Representative', biz_no: 'Business registration no.', biz_mail: 'Mail-order business no.', biz_addr: 'Address', biz_tel: 'Phone', biz_email: 'Email',
      tbd: '(to be shown before sales start)', terms: 'Terms', refund: 'Refund policy', privacy: 'Privacy Policy',
      t_pay: 'Buy a plan | HitDeck', h_pay: 'Pay on the website',
      lead_pay: 'Even if you only use an iPhone or a PC, you can buy Standard or Pro here. Your plan works on every PC and smartphone signed in to the same account.',
      not_ready: 'Web payment is not open yet. For now you can pay in the HitDeck Pad app on Android.',
      s1: '1. Choose a plan', yearly_off: 'Yearly saves 10%', launch_note: 'Launch price until March 31, 2027, regular price from April 1: Standard ₩6,500, Pro ₩11,500 a month',
      s2: '2. Sign in', login_lead: 'Sign in with the HitDeck account you use on your PC and smartphone. Your plan is saved to this account.',
      cancel_any: 'Cancel anytime', cancel_any2: 'right from My subscription, and you keep access until the paid period ends',
      s3: '3. Please check before paying',
      n_item: 'Product', n_price: 'Amount', n_first: 'First payment', n_first_v: 'Right after you register a card', n_next: 'Next automatic payment',
      n_next_v: '{0} (then every {1} on the same day)', every_month: 'month', every_year: 'year',
      notice1: 'Until you cancel, the same amount is charged automatically to your registered card every period you chose (month or year). In months without that date (e.g. the 31st), you are charged on the last day of the month.',
      notice2: 'You can cancel any time on the My subscription page. After you cancel, you keep your plan until the paid period ends.',
      notice3: 'If you have not used paid features, you can get a full refund within 7 days of payment. For yearly plans, after that we refund the rest after subtracting the monthly price for each month used.',
      notice4: 'If you pay during the free trial, you are charged today and the rest of the trial is not added to your paid period.',
      notice5: 'Card registration and payment are handled by Toss Payments. HitDeck never receives your card number.',
      agree: 'I have read the above, the Terms and the refund policy, and I agree to automatic payments.',
      pay_btn: 'Register card and pay {0}', need_agree: 'Please read the above and tick the box to agree.',
      play_warn: 'You already pay for {0} through Google Play. If you also pay here, you will be charged in both places. Pay anyway?',
      already: 'You already have a subscription bought on the website. Change or cancel it on My subscription.', manage: 'My subscription',
      working: 'Processing your payment. Please don’t close this window.',
      done_h: 'Payment complete', done_p: 'You can now use {0} ({1}). Your next payment is on {2}. It reaches your PC and smartphone within 1–2 minutes. If not, restart the app.',
      receipt: 'View receipt',
      pending_p: 'We are still confirming the payment. Please check My subscription in a few minutes. You will not be charged twice.',
      fail_h: 'Payment failed', fail_card: 'Could not register the card. {0}', fail_charge: 'The card was registered, but the payment was declined. {0} Please try another card.',
      fail_cancel: 'Payment was stopped. Start again below if you want.', fail_expired: 'This took too long. Please start again.',
      fail_login: 'You were signed out. Please sign in again and start over.', retry: 'Try again',
      t_sub: 'My subscription | HitDeck', h_sub: 'My subscription',
      sub_login: 'Sign in to see your subscription.',
      sub_none: 'You have no subscription bought on the website.', go_pay: 'Buy a plan',
      sub_play: 'Subscriptions bought through Google Play are changed or canceled in the Play Store.', play_link: 'Open Play Store subscriptions',
      st_active: 'Renews automatically', st_canceled: 'Canceled (usable until the end date)', st_past_due: 'Payment failed, retrying', st_ended: 'Ended', st_refunded: 'Ended by refund', st_processing: 'Processing',
      l_plan: 'Plan', l_state: 'Status', l_period: 'Current period', l_next: 'Next payment', l_card: 'Card', l_none: 'None',
      next_v: '{0}, {1}',
      past_due_p: 'The payment on {0} did not go through, so paid features are paused. We retry once a day, up to 3 times. To use another card, cancel and pay again on the payment page.',
      change_h: 'Change plan', change_p: 'Moving up (Standard → Pro, monthly → yearly) happens right away, and you pay only the difference after the unused part of your current period. Moving down starts at the next payment date.',
      change_btn: 'See what changes', same_plan: 'This is your current plan.',
      quote_now: 'You pay {0} now and the change happens right away. That is the new price {1} minus {2} for the unused part of your current period. The new period starts today.',
      quote_later: 'From {0} you will pay {1}. Nothing is charged now.',
      confirm_now: 'Pay {0} and change', confirm_later: 'Change from the next payment date',
      scheduled: 'Changes to {1} ({2}) on {0}.', unschedule: 'Cancel the scheduled change',
      changed_now: 'Changed. The new period runs until {0}.', changed_later: 'Scheduled. The change starts on {0}.', unscheduled: 'The scheduled change was canceled.',
      cancel_h: 'Cancel', cancel_p: 'If you cancel, nothing is charged after {0}, and from that day you only have free features. Your buttons and presets stay.',
      cancel_btn: 'Cancel subscription', cancel_arm: 'Press again to cancel', canceled_ok: 'Canceled. You can keep using it until {0}.', ended_ok: 'Your subscription has ended.',
      resume_btn: 'Undo cancel (turn automatic payment back on)', resume_ok: 'Automatic payment is back on. Next payment: {0}.',
      hist_h: 'Payment history', h_date: 'Date', h_item: 'Item', h_amount: 'Amount', h_state: 'Status',
      pay_done: 'Paid', pay_canceled: 'Refunded', pay_partial: 'Partly refunded ({0})', k_first: 'First payment', k_renewal: 'Automatic payment', k_upgrade: 'Plan upgrade',
      refund_p: 'To ask for a refund, email ad.sinabro@gmail.com with your signed-in account and the payment date. See the refund policy for the rules.'
    },
    ja: {
      standard: 'スタンダード', pro: 'プロ', month: '月額', year: '年額',
      won: '{0}ウォン', per_month: '月{0}ウォン', per_year: '年{0}ウォン', about_month: '月{0}ウォン相当',
      kakao: 'カカオでログイン', google: 'Googleでログイン', ms: 'Microsoftでログイン',
      signed_as: 'ログイン中のアカウント', other_account: '別のアカウントで', test_banner: 'テストモード、テスト用の決済のため実際の料金はかからない',
      in_app: 'プランはアプリのプラン画面で確認', loading: '読み込み中…',
      net: 'インターネット接続を確認して、もう一度試す', generic: 'しばらくしてからもう一度試す、解決しない場合は ad.sinabro@gmail.com まで連絡',
      biz_h: '事業者情報', biz_name: '商号', biz_ceo: '代表者', biz_no: '事業者登録番号', biz_mail: '通信販売業申告番号', biz_addr: '所在地', biz_tel: '電話', biz_email: 'メール',
      tbd: '（販売開始前に表示予定）', terms: '利用規約', refund: '返金ポリシー', privacy: 'プライバシーポリシー',
      t_pay: 'プランの購入 | HitDeck', h_pay: 'ウェブサイトで支払う',
      lead_pay: 'iPhoneやPCだけを使う方も、ここでスタンダード・プロを購入可能、購入したプランは同じアカウントでログインしたPCとスマートフォンで利用可能',
      not_ready: 'ウェブ決済は準備中、現在はAndroidのHitDeck Padアプリで購入可能',
      s1: '1. プランを選ぶ', yearly_off: '年額10%割引', launch_note: '発売記念価格 · 2027年3月31日まで、4月1日から通常価格 スタンダード月額 ₩6,500・プロ月額 ₩11,500',
      s2: '2. ログイン', login_lead: 'PC・スマートフォンで使っているHitDeckアカウントでログイン、購入したプランはこのアカウントに保存',
      cancel_any: 'いつでも解約', cancel_any2: '「サブスクリプション管理」からすぐ、解約後も支払い済み期間の終わりまで利用可能',
      s3: '3. お支払い前の確認',
      n_item: '商品', n_price: '決済金額', n_first: '初回決済', n_first_v: 'カード登録が終わるとすぐ', n_next: '次回の自動決済',
      n_next_v: '{0}（以後、{1}ごとに同じ日）', every_month: '1か月', every_year: '1年',
      notice1: '解約するまで、選んだ周期（1か月または1年）ごとに同じ金額を登録カードで自動決済、その日付がない月（例：31日）は月末日に決済',
      notice2: '「サブスクリプション管理」ページでいつでも解約可能、解約後も支払い済み期間の終わりまで利用可能',
      notice3: '決済から7日以内で有料機能が未使用なら全額返金、年額プランはその後も利用月数分の月額料金を差し引いて返金',
      notice4: '無料体験中の決済は当日すぐに決済、残りの体験期間は支払い期間に加算なし',
      notice5: 'カード登録と決済はToss Paymentsで処理、HitDeckはカード番号を受け取らない',
      agree: '上記の内容と利用規約・返金ポリシーを確認、自動決済に同意',
      pay_btn: 'カードを登録して{0}を支払う', need_agree: '上記の内容を確認して同意にチェック',
      play_warn: 'Google Playで{0}の定期購入をすでに支払い中、ここでも支払うと両方で別々に料金が発生、それでも支払う？',
      already: 'ウェブで購入したサブスクリプションあり、プランの変更と解約は「サブスクリプション管理」で可能', manage: 'サブスクリプション管理',
      working: '決済中、ウィンドウを閉じないこと',
      done_h: '決済が完了しました', done_p: '{0}（{1}）が利用可能、次回の決済日は{2}、PCとスマートフォンには1～2分で反映、すぐ変わらない場合はアプリを再起動',
      receipt: '領収書を見る',
      pending_p: '決済結果を確認中、数分後に「サブスクリプション管理」で確認、二重に請求されることはない',
      fail_h: '決済できなかった', fail_card: 'カードを登録できなかった {0}', fail_charge: 'カードは登録済み、決済は未承認 {0} 別のカードでもう一度試す',
      fail_cancel: '決済を中止、やり直す場合は下から開始', fail_expired: '時間切れのため最初からやり直し',
      fail_login: 'ログインが切れた、もう一度ログインして最初からやり直し', retry: 'やり直す',
      t_sub: 'サブスクリプション管理 | HitDeck', h_sub: 'サブスクリプション管理',
      sub_login: 'サブスクリプションの確認にはログインが必要',
      sub_none: 'ウェブで購入したサブスクリプションなし', go_pay: 'プランを購入する',
      sub_play: 'Google Playで購入した定期購入の変更・解約はPlayストアで', play_link: 'Playストアの定期購入を開く',
      st_active: '自動決済中', st_canceled: '解約済み（終了日まで利用可）', st_past_due: '決済に失敗、再試行中', st_ended: '終了', st_refunded: '返金により終了', st_processing: '処理中',
      l_plan: 'プラン', l_state: '状態', l_period: '利用期間', l_next: '次回の決済', l_card: 'カード', l_none: 'なし',
      next_v: '{0}、{1}',
      past_due_p: '{0}の決済ができず有料機能が停止中、1日おきに最大3回再試行、カードを変える場合は解約してから決済ページでもう一度購入',
      change_h: 'プランを変更', change_p: 'アップグレード（スタンダード → プロ、月額 → 年額）はすぐ反映、残り期間の金額を差し引いた差額だけ支払い、ダウングレードは次回の決済日から反映',
      change_btn: '変更内容を見る', same_plan: '現在のプラン',
      quote_now: '今{0}を支払うとすぐ変更、新しい料金{1}から残り期間分{2}を差し引いた金額、新しい期間は今日から',
      quote_later: '{0}から{1}の料金に変更、今は決済なし',
      confirm_now: '{0}を支払って変更', confirm_later: '次回の決済日から変更',
      scheduled: '{0}から{1}（{2}）に変更', unschedule: '変更の予約を取り消す',
      changed_now: '変更完了、新しい期間は{0}まで', changed_later: '予約完了、{0}から変更', unscheduled: '予約を取り消し',
      cancel_h: '解約', cancel_p: '解約すると{0}以降は決済されず、その日から無料機能のみ、作ったボタンとプリセットはそのまま',
      cancel_btn: '解約する', cancel_arm: 'もう一度押すと解約', canceled_ok: '解約完了、{0}まではそのまま利用可能', ended_ok: 'サブスクリプション終了',
      resume_btn: '解約を取り消す（自動決済を再開）', resume_ok: '自動決済を再開、次回の決済日は{0}',
      hist_h: '決済履歴', h_date: '決済日', h_item: '内容', h_amount: '金額', h_state: '状態',
      pay_done: '決済完了', pay_canceled: '返金', pay_partial: '一部返金（{0}）', k_first: '初回決済', k_renewal: '自動決済', k_upgrade: 'アップグレード',
      refund_p: '返金希望の場合は、ログインしたアカウントと決済日を書いて ad.sinabro@gmail.com まで送信、基準は返金ポリシーに記載'
    }
  };
  function T(k) { var a = arguments, s = (D[LANG] && D[LANG][k]) || D.ko[k] || k; return s.replace(/\{(\d)\}/g, function (_, i) { var v = a[+i + 1]; return v == null ? '' : String(v); }); }
  function money(n) { return T('won', Number(n).toLocaleString(LANG === 'ko' ? 'ko-KR' : LANG === 'ja' ? 'ja-JP' : 'en-US')); }
  function day(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    try { return d.toLocaleDateString(LANG === 'ko' ? 'ko-KR' : LANG === 'ja' ? 'ja-JP' : 'en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Seoul' }); }
    catch (e) { return d.toISOString().slice(0, 10); }
  }
  /* 서버와 같은 계산: 한국 시간 달력으로 n달 뒤, 날짜가 없으면 그달 마지막 날 */
  function addMonthsKst(from, months) {
    var K = 9 * 3600e3, f = new Date(from.getTime() + K);
    var y = f.getUTCFullYear(), m = f.getUTCMonth() + months, ty = y + Math.floor(m / 12), tm = ((m % 12) + 12) % 12;
    var dim = new Date(Date.UTC(ty, tm + 1, 0)).getUTCDate();
    return new Date(Date.UTC(ty, tm, Math.min(f.getUTCDate(), dim), f.getUTCHours(), f.getUTCMinutes()) - K);
  }
  function applyText(root) {
    document.documentElement.lang = LANG;
    (root || document).querySelectorAll('[data-t]').forEach(function (el) { el.textContent = T(el.getAttribute('data-t')); });
  }
  function $(id) { return document.getElementById(id); }
  function show(id, on) { var el = typeof id === 'string' ? $(id) : id; if (el) el.hidden = !on; }

  /* 히트덱 패드 앱(안드로이드) 안인지 — 구글 플레이 정책상 앱 안에서는 외부 결제를 안내하지 않는다 */
  var IN_APP = /HitDeckPad/.test(navigator.userAgent) || !!window.HitDeckApp;

  /* ── 로그인 (delete-account.html과 같은 방식) ── */
  var sb = null;
  if (window.supabase && window.HDAuth && !IN_APP)
    sb = HDAuth.client(SB_URL, SB_KEY, { auth: { flowType: 'implicit', detectSessionInUrl: true, persistSession: true } });
  async function session() {
    if (!sb) return null;
    try { var r = await sb.auth.getSession(); return r.data.session; } catch (e) { return null; }
  }
  function login(provider, back) {
    if (!sb) return;
    var o = { redirectTo: back };
    if (provider === 'google') o.queryParams = { prompt: 'select_account' };
    if (provider === 'azure') o.scopes = 'email';
    sb.auth.signInWithOAuth({ provider: provider, options: o });
  }
  async function logout() { if (sb) try { await sb.auth.signOut({ scope: 'local' }); } catch (e) { } }

  /* ── 서버 부르기 ── */
  async function api(action, data) {
    var s = await session();
    var body = Object.assign({ action: action }, data || {});
    try {
      var r = await fetch(FN, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', apikey: SB_KEY, Authorization: 'Bearer ' + (s ? s.access_token : SB_KEY) },
        body: JSON.stringify(body)
      });
      var j = {};
      try { j = await r.json(); } catch (e) { }
      j._status = r.status;
      return j;
    } catch (e) { return { error: 'net', _status: 0 }; }
  }

  function bizHtml() {
    var rows = [['biz_name', '히트랩스 (HitLabs)'], ['biz_ceo', '김수현'], ['biz_no', '843-14-03395'],
      ['biz_mail', '제2026-인천검단-0744호'], ['biz_addr', '인천광역시 검단구 학나래1로 7, 7102동 1404호 (마전동, e편한세상 검단에코비스타)'], ['biz_tel', '070-7106-4090'], ['biz_email', 'ad.sinabro@gmail.com']];
    var h = '<h3>' + T('biz_h') + '</h3><dl class="biz">';
    rows.forEach(function (r) { h += '<dt>' + T(r[0]) + '</dt><dd>' + (r[1] ? r[1].replace(/</g, '&lt;') : '<span class="tbd">' + T('tbd') + '</span>') + '</dd>'; });
    h += '</dl><p class="links"><a href="terms.html#ko">' + T('terms') + '</a> · <a href="terms.html#refund">' + T('refund') + '</a> · <a href="' + (LANG === 'ko' ? '' : LANG + '/') + 'privacy.html">' + T('privacy') + '</a></p>';
    return h;
  }

  window.WebPay = {
    LANG: LANG, T: T, money: money, day: day, addMonthsKst: addMonthsKst, applyText: applyText, $: $, show: show,
    IN_APP: IN_APP, sb: sb, session: session, login: login, logout: logout, api: api, bizHtml: bizHtml, TERMS_VERSION: TERMS_VERSION
  };
})();
