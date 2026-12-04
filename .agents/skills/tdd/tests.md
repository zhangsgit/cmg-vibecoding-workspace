<!-- 由 scripts/codex_sync.py 从 .claude/skills/tdd/tests.md 生成，请勿手改 -->
# 好测试与坏测试

本文 Java 示例用于业务仓库的单元测试或必要内部集成测试。验收方式按任务行为和风险选择，已有覆盖充分时复用，不强制每项有独立脚本。选择 Python 接口验收时，在实施中按需准备 workspace 的 `acceptance/<TASK-ID>/` 脚本，通过实际接口断言结果；数据需要时使用隔离环境并失败清理。实际验收前具备可执行入口，业务默认单测不运行这些待实现脚本。

## 好测试

**通过真实接口验证**：从公开入口调用，断言调用方关心的结果，
单元测试可隔离协作依赖，但被测业务逻辑实际执行。

```java
// 好：断言可观察的业务结果
@Test
@DisplayName("有效购物车可以完成结算")
void checkout_withValidCart_returnsConfirmed() {
    Cart cart = Cart.create();
    cart.add(product);

    CheckoutResult result = checkoutService.checkout(cart, paymentMethod);

    assertThat(result.status()).isEqualTo(OrderStatus.CONFIRMED);
}
```

特征：

- 验证业务行为或调用方关心的结果
- 只使用公开 API
- 内部重构后仍然成立
- 描述 WHAT（做什么），不描述 HOW（怎么做）
- 每个测试只针对一个逻辑断言

## 坏测试

**实现细节测试**：只验证内部调用，行为错误也可能通过。使用 Mock 本身不是问题，问题在于缺少结果断言。

```java
// 坏：断言内部协作对象的调用
@Test
void checkout_callsPaymentService() {
    checkoutService.checkout(cart, paymentMethod);

    verify(paymentService).process(cart.total());
    verify(paymentService, times(1)).process(any());
}
```

危险信号：

- 替身被测逻辑，或仅凭协作调用记录断言业务正确
- 测试私有方法
- 断言调用次数或调用顺序
- 行为不变的重构导致测试失败
- 测试名描述 HOW 而不是 WHAT
- 绕过接口，从外部手段验证

```java
// 坏：绕过接口直接查库断言
@Test
void createUser_savesToDatabase() {
    userService.createUser(new CreateUserCommand("Alice"));

    Map<String, Object> row = jdbcTemplate.queryForMap(
            "SELECT * FROM users WHERE name = ?", "Alice");
    assertThat(row).isNotEmpty();
}

// 好：通过接口验证最终结果
@Test
void createUser_makesUserRetrievable() {
    User user = userService.createUser(new CreateUserCommand("Alice"));

    User retrieved = userService.getUser(user.id());

    assertThat(retrieved.name()).isEqualTo("Alice");
}
```

需要确认数据库最终状态时，例如事务、批量写或约束冲突，应安排真实数据库集成验收。可以从 Service 或实际 HTTP 入口触发，必要时查库确认最终状态；不能用 Mock 内部调用替代。开发阶段仍以隔离数据库的快速单测推进，不要求每轮启动容器。

**同义反复测试**：期望值按实现的方式重新算一遍，
测试按构造必然通过。

```java
// 坏：期望值用与实现相同的逻辑重算
@Test
void calculateTotal_sumsLineItems() {
    List<Item> items = List.of(new Item(10), new Item(5));
    int expected = items.stream().mapToInt(Item::price).sum();

    assertThat(orderCalculator.calculateTotal(items)).isEqualTo(expected);
}

// 好：期望值是独立的已知字面量
@Test
void calculateTotal_sumsLineItems() {
    List<Item> items = List.of(new Item(10), new Item(5));

    assertThat(orderCalculator.calculateTotal(items)).isEqualTo(15);
}
```
