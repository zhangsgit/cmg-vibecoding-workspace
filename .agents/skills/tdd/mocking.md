<!-- 由 scripts/codex_sync.py 从 .claude/skills/tdd/mocking.md 生成，请勿手改 -->
# 何时使用替身

只在**系统边界**使用替身：

- 外部 API（支付、短信、邮件等）
- 数据库（集成测试优先真实测试库；单元测试中用 Mock 隔离）
- 时间与随机（注入 `Clock`、`Random`）
- 文件系统（视情况）

不要替身：

- 自己的类或模块
- 内部协作对象
- 任何你能控制的实现

## 设计便于替换的接口

在系统边界上，设计容易替换和替身的接口：

**1. 依赖注入**

由外部传入依赖，而不是在内部创建：

```java
// 容易替身
public class PaymentProcessor {
    private final PaymentClient paymentClient;

    public PaymentProcessor(PaymentClient paymentClient) {
        this.paymentClient = paymentClient;
    }

    public PaymentResult process(Order order) {
        return paymentClient.charge(order.total());
    }
}

// 难以替身
public class PaymentProcessor {
    public PaymentResult process(Order order) {
        StripeClient client = new StripeClient(System.getenv("STRIPE_KEY"));
        return client.charge(order.total());
    }
}
```

时间、随机等易变依赖同样通过构造器注入（如 `Clock`），
测试中传入固定值，不在业务代码里直接调用 `LocalDateTime.now()`
或 `Math.random()`。

**2. 优先按操作拆分窄接口，而不是一个通用客户端**

为每个外部操作定义具体方法，避免在一个通用方法里做条件分支：

```java
// 好：每个方法可独立替身
public interface UserApi {
    User getUser(String id);
    List<Order> getOrders(String userId);
    Order createOrder(CreateOrderRequest request);
}

// 坏：替身时需要在 Mock 里写条件分支
public interface Api {
    <T> T call(String endpoint, Object request, Class<T> responseType);
}
```

按操作拆分的接口意味着：

- 每个替身只返回一种确定的形状
- 测试准备阶段没有条件逻辑
- 一眼能看出测试覆盖了哪些操作
- 每个操作都有独立类型

数据库集成测试不使用替身，直接用真实数据库
（如 Testcontainers + MySQL）；单元测试通过 Mockito
隔离数据库、Redis、Kafka 和第三方服务。
