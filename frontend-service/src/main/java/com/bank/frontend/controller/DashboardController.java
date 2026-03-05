package com.bank.frontend.controller;

import com.bank.frontend.model.CustomerDto;
import com.bank.frontend.service.BankingApiService;
import jakarta.validation.Valid;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.validation.BindingResult;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import java.math.BigDecimal;

@Controller
public class DashboardController {

    private static final Logger log = LoggerFactory.getLogger(DashboardController.class);

    private final BankingApiService bankingApiService;

    public DashboardController(BankingApiService bankingApiService) {
        this.bankingApiService = bankingApiService;
    }

    @GetMapping("/")
    public String dashboard(Model model) {
        try {
            model.addAttribute("customers", bankingApiService.getAllCustomers());
        } catch (Exception ex) {
            log.error("Failed to load customers", ex);
            model.addAttribute("error", "Could not load customers: " + ex.getMessage());
            model.addAttribute("customers", java.util.Collections.emptyList());
        }
        return "dashboard";
    }

    // ---- Customers ----

    @GetMapping("/customers/new")
    public String newCustomerForm(Model model) {
        model.addAttribute("customer", new CustomerDto());
        return "customer/form";
    }

    @PostMapping("/customers")
    public String createCustomer(
            @Valid @ModelAttribute("customer") CustomerDto dto,
            BindingResult result,
            RedirectAttributes redirectAttributes) {
        if (result.hasErrors()) {
            return "customer/form";
        }
        try {
            CustomerDto created = bankingApiService.createCustomer(dto);
            redirectAttributes.addFlashAttribute("success",
                "Customer created: " + created.getFirstName() + " " + created.getLastName());
        } catch (Exception ex) {
            log.error("Failed to create customer", ex);
            redirectAttributes.addFlashAttribute("error",
                "Failed to create customer: " + ex.getMessage());
        }
        return "redirect:/";
    }

    // ---- Accounts ----

    @GetMapping("/accounts/new")
    public String newAccountForm(Model model) {
        try {
            model.addAttribute("customers", bankingApiService.getAllCustomers());
        } catch (Exception ex) {
            model.addAttribute("customers", java.util.Collections.emptyList());
        }
        return "account/form";
    }

    @PostMapping("/accounts")
    public String createAccount(
            @RequestParam Long customerId,
            @RequestParam String accountType,
            RedirectAttributes redirectAttributes) {
        try {
            bankingApiService.createAccount(customerId, accountType);
            redirectAttributes.addFlashAttribute("success", "Account created successfully");
        } catch (Exception ex) {
            log.error("Failed to create account", ex);
            redirectAttributes.addFlashAttribute("error",
                "Failed to create account: " + ex.getMessage());
        }
        return "redirect:/";
    }

    @GetMapping("/accounts/{customerId}")
    public String viewAccounts(@PathVariable Long customerId, Model model) {
        try {
            model.addAttribute("accounts",
                bankingApiService.getAccountsByCustomer(customerId));
            model.addAttribute("customer",
                bankingApiService.getCustomer(customerId));
        } catch (Exception ex) {
            log.error("Failed to load accounts", ex);
            model.addAttribute("error", "Could not load accounts: " + ex.getMessage());
        }
        return "account/list";
    }

    // ---- Transactions ----

    @GetMapping("/transactions/new")
    public String transactionForm(Model model) {
        try {
            model.addAttribute("customers", bankingApiService.getAllCustomers());
        } catch (Exception ex) {
            model.addAttribute("customers", java.util.Collections.emptyList());
        }
        return "transaction/form";
    }

    @PostMapping("/transactions/deposit")
    public String deposit(
            @RequestParam Long accountId,
            @RequestParam BigDecimal amount,
            @RequestParam(required = false) String description,
            RedirectAttributes redirectAttributes) {
        try {
            bankingApiService.deposit(accountId, amount, description);
            redirectAttributes.addFlashAttribute("success", "Deposit successful");
        } catch (Exception ex) {
            log.error("Deposit failed", ex);
            redirectAttributes.addFlashAttribute("error",
                "Deposit failed: " + ex.getMessage());
        }
        return "redirect:/";
    }

    @PostMapping("/transactions/transfer")
    public String transfer(
            @RequestParam Long fromAccountId,
            @RequestParam Long toAccountId,
            @RequestParam BigDecimal amount,
            @RequestParam(required = false) String description,
            RedirectAttributes redirectAttributes) {
        try {
            bankingApiService.transfer(fromAccountId, toAccountId, amount, description);
            redirectAttributes.addFlashAttribute("success", "Transfer successful");
        } catch (Exception ex) {
            log.error("Transfer failed", ex);
            redirectAttributes.addFlashAttribute("error",
                "Transfer failed: " + ex.getMessage());
        }
        return "redirect:/";
    }

    @GetMapping("/transactions/{accountId}")
    public String viewTransactions(@PathVariable Long accountId, Model model) {
        try {
            model.addAttribute("transactions",
                bankingApiService.getTransactionsByAccount(accountId));
            model.addAttribute("account",
                bankingApiService.getAccount(accountId));
        } catch (Exception ex) {
            log.error("Failed to load transactions", ex);
            model.addAttribute("error", "Could not load transactions: " + ex.getMessage());
        }
        return "transaction/list";
    }
}
