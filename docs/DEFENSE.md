# Hobby Games Kazakhstan · 10-minute defense

The presentation uses three business slides and one live order. Five speakers have eight minutes to present and demonstrate the system. The final two minutes are for questions.

## Set up before the clock starts

1. Start the shared FastAPI application and the storefront using the [README](../README.md). Use a fresh PostgreSQL demo database so Carcassonne starts with **3 boxes**, the customer has **1 paid order**, and no Carcassonne shipment is open.
2. Sign in to the same application in three separate tabs. Keep the customer tab in a narrow viewport to show the mobile layout.

   | Tab | Account | Starting screen |
   | --- | --- | --- |
   | Customer | `customer@example.test` | **My account** |
   | Employee | `employee@example.test` | **Staff workspace → Inventory** |
   | Manager | `manager@example.test` | **Manager dashboard** |

3. In the employee tab, confirm Carcassonne is at 3 boxes with a minimum of 2 and a target of 8. In the manager tab, refresh and note the four starting values. Leave the three-slide deck open in a separate tab.

## The eight-minute walkthrough

| Time | Speaker | On screen | What to say and do |
| --- | --- | --- | --- |
| 0:00–0:45 | Tileuzhan Ayala | Slide 1 · A game for four in 45 minutes | “We built a pilot for one Hobby Games store in Almaty. Choosing a game within budget takes time, customers need to know when an order is ready, and staff need to spot stock shortages early. We’ll follow one order from a phone to the pickup counter.” |
| 0:45–1:35 | Razyyev Ibrakhim | Slide 2 · From Carcassonne to Azul, then customer **Game finder** | “A shopper who already knows Carcassonne can check player count and duration on Kaspi or read buyer reviews on Flip. Our finder can start with the group’s plans and a game they like.” Enter **4 players**, **45 minutes**, **₸15,000**, and **Carcassonne** as the favorite. Select **Find games**. Point to Azul as the first result in the demo catalog and explain the shared tile mechanic, genre and difficulty. |
| 1:35–2:45 | Tileuzhan Ayala | Customer **Shop** | “For the pickup walkthrough we’ll buy Carcassonne. The store shows the quantity available in PostgreSQL.” Search for **Carcassonne**, select **Add to cart**, open **Cart (1)** and select **Pay (test)**. Show the **₸6,990** paid total and note the eight-character reference for the employee. |
| 2:45–3:35 | Tilektes Ismail | Customer order confirmation, then employee queue | “ERP looks up prices on the server. A test payment writes the receipt, updates the order and deducts one box in a database transaction. Retrying that payment returns the existing result. The employee queue reads the same order record.” Point to the matching order reference in both views. |
| 3:35–5:20 | Uralbayev Almat | **Staff workspace → Orders**, then **Inventory** | Refresh **Orders** and find the new order by its reference. Select **Start packing**, then **Mark ready**. Open **Inventory**, check **Low stock only** and find Carcassonne. “We have two boxes left, which meets the reorder threshold. The target is eight, so the system suggests six more. Steppe Games has a two-day lead time.” |
| 5:20–6:25 | Yeerhanati Bahetikailaide | Customer order tracking and **My account** | Reload the order list with its **Refresh** control or reopen its section. Match the order reference and show **Ready for pickup**. Reopen or refresh **My account**. “This shopper went from one paid order to two and now qualifies for a single 10% discount on their next eligible order. Employees can advance pickup status, managers see sales totals, and customers can view their own history.” |
| 6:25–7:15 | Razyyev Ibrakhim | **Manager dashboard** | Select **Refresh data**. Point to all four KPIs. Revenue rose by **₸6,990**, paid orders rose by **1**, average order value recalculated, and the low-stock count rose by **1**. Point to Carcassonne in **Stock watch** and explain how the manager uses the threshold and reorder quantity to plan purchases. |
| 7:15–8:00 | Uralbayev Almat | Slide 3 · A 12-month rollout for one store | “Our classroom estimate is ₸1.2 million. We’d start by counting stock and setting up accounts, then pilot pickup and train both shifts. After that we’d train staff to receive deliveries and show managers how to review stockouts and pickup times before expanding.” |
| 8:00–10:00 | All speakers | Questions | Answer on the relevant screen or point to the code when asked how it works. |

### Expected checkpoint values

With the fresh seed and exactly one ₸6,990 order, the expected dashboard values are as follows.

| KPI | Before | After |
| --- | ---: | ---: |
| Total revenue | ₸282,300 | ₸289,290 |
| Paid orders | 20 | 21 |
| Average order value | ₸14,115.00 | ₸13,775.71 |
| Low stock products | 3 | 4 |

If asked to continue the order, select **Mark picked up** in the employee queue and refresh the customer’s order list. If asked to show replenishment, use **Record reorder** for six Carcassonne boxes, then **Receive stock**. The on-hand count stays at two while the shipment is open and reaches eight when it is received. Save those actions for after the dashboard checkpoint.

## Questions each speaker should be ready to answer

| Speaker | Own module | Another module |
| --- | --- | --- |
| Ismail | **What happens when two customers try to buy the last box?** The stock update checks availability inside the payment transaction. Only one transaction can deduct the last unit. The other rolls back its receipt and stock changes. | **How does BI count the order?** It queries paid, non-cancelled orders from the same database and uses the final charge after any CRM discount. |
| Ayala | **Where do prices and stock come from?** The shop loads them through the catalog API. ERP computes the total using database prices and checks stock again at payment. | **How does the employee’s status reach the storefront?** Both screens read the same order. The customer’s order list fetches the current status from the API when refreshed. |
| Almat | **Why does two boxes trigger a reorder of six?** Two meets the minimum threshold, and six raises stock to the target of eight. A recorded shipment prevents another open purchase for that game. Receiving it updates the stock once. | **What happens to stock when you mark an order ready?** That action updates fulfillment status. The payment transaction already deducted the purchased quantity. |
| Bahetikailaide | **Who gets the 10% offer?** A customer qualifies after two paid, non-cancelled orders. The server applies it to one eligible future order and records its redemption when payment succeeds. | **Why does an account’s role matter at the API?** Authentication resolves the current role from the session. Fulfillment requires an employee, and the dashboard requires a manager. The order endpoints scope customer reads to the signed-in account. |
| Ibrakhim | **Why did Azul rank first?** The finder filters in-stock games by group size, duration and budget, then compares the remaining games to Carcassonne using genre, difficulty and mechanics. Azul shares all three in the seed catalog. | **Why can average order value go down while revenue rises?** The new order adds ₸6,990, which is below the previous average of ₸14,115. The dashboard also increases the denominator by one order. |

## Репетиция

- Сначала один раз пройдите весь сценарий с таймером. Для защиты используйте другую базу с теми же начальными данными. Повторная покупка на базе с репетиции меняет остаток и скидку.
- Держите три вкладки открытыми под разными ролями. После смены статуса обновляйте список заказов кнопкой приложения. Сверяйте новый заказ по последним восьми символам ID, так как в истории есть ещё один заказ Carcassonne.
- Если отстаёте от таймера, покажите только первое место в **Game finder** и один ряд в **Stock watch**. Оставьте последние две минуты на вопросы.

## If the examiner asks for a live change

Practise each exercise on a fresh rehearsal instance. The paths below start at the repository root. The one-command demo builds the UI at startup, so restart it after editing. A restart also restores the starting data. Keep the original values for the timed demo.

| Change to try | Where to look | What should change |
| --- | --- | --- |
| Raise Carcassonne's initial price by ₸100 | `backend/app/inventory/demo.py`, the price assignment for index 0 | The new price appears in the catalog and ERP receipt. Historical seed totals change too. |
| Change the default search duration to 30 minutes | `frontend/src/features/recommendations/GameFinder.tsx`, the `max_minutes` input | Azul takes 40 minutes and disappears from the picks. |
| Change the target stock from 8 to 10 | `backend/app/inventory/demo.py`, the inventory insert | After selling one Carcassonne, staff and manager should see an eight-box reorder. |
| Adjust the one-time reward to 15% | `backend/app/crm/checkout.py`, `DISCOUNT_PERCENT` | After the second paid order, the profile and next cart show 15%. Checkout calculates the amount on the server. |
| Show two recommendations | `backend/app/recommendations/engine.py`, the slice of `ranked` | With the original filters, the finder returns Azul and Cascadia. |

For access questions, open `backend/app/auth/routes.py` and locate `require_role`. The server checks the current account on every protected request. For the complete example, follow `backend/test_final_flow.py` from login to payment, pickup, receipt and the next purchase.
