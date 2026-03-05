package com.bank.core.controller;

import com.bank.core.model.Account;
import com.bank.core.service.AccountService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.util.List;

@RestController
@RequestMapping("/api/accounts")
public class AccountController {

    private static final Logger log = LoggerFactory.getLogger(AccountController.class);

    private final AccountService accountService;

    public AccountController(AccountService accountService) {
        this.accountService = accountService;
    }

    @PostMapping
    public ResponseEntity<Account> createAccount(
            @Valid @RequestBody CreateAccountRequest request) {
        Account created = accountService.createAccount(
            request.getCustomerId(), request.getAccountType());
        return ResponseEntity.status(HttpStatus.CREATED).body(created);
    }

    @GetMapping("/{id}")
    public ResponseEntity<Account> getAccount(@PathVariable Long id) {
        return ResponseEntity.ok(accountService.getAccount(id));
    }

    @GetMapping("/{id}/balance")
    public ResponseEntity<BalanceResponse> getBalance(@PathVariable Long id) {
        BigDecimal balance = accountService.getBalance(id);
        return ResponseEntity.ok(new BalanceResponse(id, balance));
    }

    @GetMapping("/customer/{customerId}")
    public ResponseEntity<List<Account>> getAccountsByCustomer(
            @PathVariable Long customerId) {
        return ResponseEntity.ok(accountService.getAccountsByCustomer(customerId));
    }

    @PutMapping("/{id}/balance")
    public ResponseEntity<Void> updateBalance(
            @PathVariable Long id,
            @RequestBody BalanceUpdateRequest request) {
        accountService.updateBalance(id, request.getAmount());
        return ResponseEntity.ok().build();
    }

    // ---- Inner request/response classes (replaces records for clarity) ----

    public static class CreateAccountRequest {
        @NotNull
        private Long customerId;
        @NotNull
        private Account.AccountType accountType;

        public CreateAccountRequest() {}
        public Long getCustomerId() { return customerId; }
        public Account.AccountType getAccountType() { return accountType; }
        public void setCustomerId(Long customerId) { this.customerId = customerId; }
        public void setAccountType(Account.AccountType accountType) { this.accountType = accountType; }
    }

    public static class BalanceResponse {
        private Long accountId;
        private BigDecimal balance;

        public BalanceResponse() {}
        public BalanceResponse(Long accountId, BigDecimal balance) {
            this.accountId = accountId;
            this.balance = balance;
        }
        public Long getAccountId() { return accountId; }
        public BigDecimal getBalance() { return balance; }
    }

    public static class BalanceUpdateRequest {
        private BigDecimal amount;

        public BalanceUpdateRequest() {}
        public BigDecimal getAmount() { return amount; }
        public void setAmount(BigDecimal amount) { this.amount = amount; }
    }
}
