package com.bank.transaction.controller;

import com.bank.transaction.model.Transaction;
import com.bank.transaction.service.TransactionService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.util.List;

@RestController
@RequestMapping("/api/transactions")
public class TransactionController {

    private static final Logger log = LoggerFactory.getLogger(TransactionController.class);

    private final TransactionService transactionService;

    public TransactionController(TransactionService transactionService) {
        this.transactionService = transactionService;
    }

    @PostMapping("/deposit")
    public ResponseEntity<Transaction> deposit(
            @Valid @RequestBody DepositRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(transactionService.deposit(
                req.getAccountId(), req.getAmount(), req.getDescription()));
    }

    @PostMapping("/withdraw")
    public ResponseEntity<Transaction> withdraw(
            @Valid @RequestBody WithdrawRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(transactionService.withdraw(
                req.getAccountId(), req.getAmount(), req.getDescription()));
    }

    @PostMapping("/transfer")
    public ResponseEntity<Transaction> transfer(
            @Valid @RequestBody TransferRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(transactionService.transfer(
                req.getFromAccountId(), req.getToAccountId(),
                req.getAmount(), req.getDescription()));
    }

    @GetMapping("/account/{accountId}")
    public ResponseEntity<List<Transaction>> getTransactions(
            @PathVariable Long accountId) {
        return ResponseEntity.ok(
            transactionService.getTransactionsByAccount(accountId));
    }

    // ---- Request classes ----

    public static class DepositRequest {
        @NotNull private Long accountId;
        @NotNull @DecimalMin("0.01") private BigDecimal amount;
        private String description;

        public DepositRequest() {}
        public Long getAccountId() { return accountId; }
        public BigDecimal getAmount() { return amount; }
        public String getDescription() { return description; }
        public void setAccountId(Long accountId) { this.accountId = accountId; }
        public void setAmount(BigDecimal amount) { this.amount = amount; }
        public void setDescription(String description) { this.description = description; }
    }

    public static class WithdrawRequest {
        @NotNull private Long accountId;
        @NotNull @DecimalMin("0.01") private BigDecimal amount;
        private String description;

        public WithdrawRequest() {}
        public Long getAccountId() { return accountId; }
        public BigDecimal getAmount() { return amount; }
        public String getDescription() { return description; }
        public void setAccountId(Long accountId) { this.accountId = accountId; }
        public void setAmount(BigDecimal amount) { this.amount = amount; }
        public void setDescription(String description) { this.description = description; }
    }

    public static class TransferRequest {
        @NotNull private Long fromAccountId;
        @NotNull private Long toAccountId;
        @NotNull @DecimalMin("0.01") private BigDecimal amount;
        private String description;

        public TransferRequest() {}
        public Long getFromAccountId() { return fromAccountId; }
        public Long getToAccountId() { return toAccountId; }
        public BigDecimal getAmount() { return amount; }
        public String getDescription() { return description; }
        public void setFromAccountId(Long fromAccountId) { this.fromAccountId = fromAccountId; }
        public void setToAccountId(Long toAccountId) { this.toAccountId = toAccountId; }
        public void setAmount(BigDecimal amount) { this.amount = amount; }
        public void setDescription(String description) { this.description = description; }
    }
}
